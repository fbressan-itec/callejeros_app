"""Tests de leer y escribir comentarios (BK-10a)."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.test import APIClient

from apps.alerts.models import Alert
from apps.alerts.tests.factories import AlertFactory
from apps.comments.models import Comment
from apps.comments.services import (
    ALERT_NOT_PUBLIC_ERROR,
    ALERT_RESOLVED_ERROR,
    MAX_TEXT_LENGTH,
    TEXT_REQUIRED_ERROR,
    TEXT_TOO_LONG_ERROR,
    create_comment,
    get_author_display_name,
)
from apps.comments.tests.factories import (
    CommentFactory,
    NewsCommentFactory,
    auth_client,
    make_hidden_comment,
)
from apps.news.tests.factories import NewsFactory, make_user
from apps.users.models import RoleCode
from apps.users.tests.factories import UserFactory

pytestmark = pytest.mark.django_db

ALL_ROLES = [RoleCode.MEMBER, RoleCode.VERIFIED_SHELTER, RoleCode.STAFF, RoleCode.ADMIN]
MODERATORS = [RoleCode.STAFF, RoleCode.ADMIN]


def _alert_url(alert) -> str:
    return reverse("comments:alert-comments", args=[alert.pk])


def _news_url(news) -> str:
    return reverse("comments:news-comments", args=[news.pk])


def _texts(response) -> list[str]:
    assert response.status_code == 200
    return [item["text"] for item in response.json()["results"]]


def _hide(alert: Alert) -> Alert:
    alert.is_hidden = True
    alert.save()
    return alert


def _deactivate_publisher(alert: Alert) -> Alert:
    alert.published_by.is_active = False
    alert.published_by.save()
    return alert


class TestList:
    def test_public_oldest_first_and_only_of_that_target(self):
        alert, news = AlertFactory(), NewsFactory()
        newer = CommentFactory(alert=alert, text="segundo")
        older = CommentFactory(alert=alert, text="primero")
        Comment.objects.filter(pk=older.pk).update(created_at=timezone.now() - timedelta(hours=1))
        NewsCommentFactory(news=news, text="noticia")
        CommentFactory(text="otra alerta")

        assert _texts(APIClient().get(_alert_url(alert))) == [older.text, newer.text]
        assert _texts(APIClient().get(_news_url(news))) == ["noticia"]

    def test_paginates_12_without_a_query_per_comment(self, django_assert_num_queries):
        alert = AlertFactory()
        CommentFactory.create_batch(13, alert=alert)

        with django_assert_num_queries(3):  # alerta, cantidad y comentarios
            body = APIClient().get(_alert_url(alert)).json()

        assert body["count"] == 13
        assert len(body["results"]) == 12
        assert body["next"] is not None

    def test_skips_deleted_hidden_and_inactive_authors(self):
        alert = AlertFactory()
        CommentFactory(alert=alert, text="visible")
        CommentFactory(alert=alert, is_active=False)
        make_hidden_comment(alert=alert)
        CommentFactory(alert=alert, author=UserFactory(is_active=False))

        assert _texts(APIClient().get(_alert_url(alert))) == ["visible"]

    def test_comments_come_back_when_the_author_is_reactivated(self):
        comment = CommentFactory(author=UserFactory(is_active=False))
        assert _texts(APIClient().get(_alert_url(comment.alert))) == []

        comment.author.is_active = True
        comment.author.save()

        assert _texts(APIClient().get(_alert_url(comment.alert))) == [comment.text]

    def test_author_fields_have_no_private_data(self):
        author = make_user(
            RoleCode.STAFF, first_name="Carla", last_name="Martínez", photo="users/carla.jpg"
        )
        comment = CommentFactory(author=author)

        item = APIClient().get(_alert_url(comment.alert)).json()["results"][0]

        assert set(item) == {"id", "text", "author", "created_at"}
        assert set(item["author"]) == {"id", "display_name", "role", "photo"}
        assert item["author"]["display_name"] == "Carla M."
        assert item["author"]["role"]["code"] == RoleCode.STAFF
        assert item["author"]["photo"] == "users/carla.jpg"

    @pytest.mark.parametrize("viewer_role", [None, *MODERATORS])
    def test_photo_is_hidden_from_everyone_if_the_author_prefers(self, viewer_role):
        author = UserFactory(photo="users/foto.jpg")
        author.preferences.show_photo_in_comments = False
        author.preferences.save()
        comment = CommentFactory(author=author)
        client = auth_client(make_user(viewer_role)) if viewer_role else APIClient()

        item = client.get(_alert_url(comment.alert)).json()["results"][0]

        assert item["author"]["photo"] is None

    def test_resolved_alert_keeps_its_comments(self):
        comment = CommentFactory(alert=AlertFactory(status=Alert.Status.RESOLVED))

        assert _texts(APIClient().get(_alert_url(comment.alert))) == [comment.text]

    @pytest.mark.parametrize("restrict", [_hide, _deactivate_publisher])
    def test_not_public_alert_is_read_only_by_moderators(self, restrict):
        comment = CommentFactory()
        alert = restrict(comment.alert)
        url = _alert_url(alert)

        for role in MODERATORS:
            assert _texts(auth_client(make_user(role)).get(url)) == [comment.text]
        assert APIClient().get(url).status_code == 404
        assert auth_client(UserFactory()).get(url).status_code == 404
        assert auth_client(comment.author).get(url).status_code == 404

    def test_the_author_of_a_hidden_alert_does_not_read_its_comments(self):
        alert = _hide(AlertFactory())

        assert auth_client(alert.published_by).get(_alert_url(alert)).status_code == 404

    def test_missing_or_not_visible_targets_return_404(self):
        for alert_id in (999999, AlertFactory(is_active=False).pk):
            url = reverse("comments:alert-comments", args=[alert_id])
            assert APIClient().get(url).status_code == 404
        staff_client = auth_client(make_user(RoleCode.STAFF))
        for news in (
            NewsFactory(is_active=False),
            NewsFactory(author=make_user(RoleCode.STAFF, is_active=False)),
        ):
            assert staff_client.get(_news_url(news)).status_code == 404


class TestCreate:
    @pytest.mark.parametrize("role", ALL_ROLES)
    def test_any_role_comments_and_is_published_at_once(self, role):
        user = make_user(role)
        for target, url in (
            (alert := AlertFactory(), _alert_url(alert)),
            (news := NewsFactory(), _news_url(news)),
        ):
            response = auth_client(user).post(url, {"text": "Lo vi"}, format="json")

            assert response.status_code == 201
            comment = Comment.objects.get(pk=response.json()["id"])
            assert comment.author == user
            assert target in (comment.alert, comment.news)
            assert _texts(APIClient().get(url)) == ["Lo vi"]

    def test_the_publisher_can_comment_on_the_own_alert(self):
        alert = AlertFactory()

        response = auth_client(alert.published_by).post(_alert_url(alert), {"text": "Gracias"})

        assert response.status_code == 201

    def test_requires_session(self):
        for url in (_alert_url(AlertFactory()), _news_url(NewsFactory())):
            assert APIClient().post(url, {"text": "Hola"}).status_code == 401
        assert Comment.objects.count() == 0

    def test_service_rejects_an_inactive_user(self):
        with pytest.raises(PermissionDenied):
            create_comment(actor=UserFactory(is_active=False), text="Hola", alert=AlertFactory())

    @pytest.mark.parametrize(
        ("payload", "error"),
        [
            ({}, TEXT_REQUIRED_ERROR),
            ({"text": "   \n "}, TEXT_REQUIRED_ERROR),
            ({"text": "a" * (MAX_TEXT_LENGTH + 1)}, TEXT_TOO_LONG_ERROR),
        ],
    )
    def test_validates_the_text(self, payload, error):
        response = auth_client(UserFactory()).post(
            _alert_url(AlertFactory()), payload, format="json"
        )

        assert response.status_code == 400
        assert response.json()["text"] == [error]

    def test_trims_and_keeps_line_breaks_and_plain_text(self):
        text = "<b>Hola</b>\r\nchau"

        response = auth_client(UserFactory()).post(
            _alert_url(AlertFactory()), {"text": f"  {text}  "}, format="json"
        )

        assert response.json()["text"] == "<b>Hola</b>\nchau"

    def test_accepts_the_max_length(self):
        response = auth_client(UserFactory()).post(
            _alert_url(AlertFactory()), {"text": "a" * MAX_TEXT_LENGTH}, format="json"
        )

        assert response.status_code == 201

    def test_resolved_alert_does_not_receive_comments(self):
        alert = AlertFactory(status=Alert.Status.RESOLVED)

        response = auth_client(make_user(RoleCode.ADMIN)).post(_alert_url(alert), {"text": "Hola"})

        assert response.status_code == 400
        assert response.json()["detail"] == [ALERT_RESOLVED_ERROR]

    @pytest.mark.parametrize("restrict", [_hide, _deactivate_publisher])
    def test_nobody_comments_on_a_not_public_alert(self, restrict):
        alert = restrict(AlertFactory())

        assert auth_client(UserFactory()).post(_alert_url(alert), {"text": "a"}).status_code == 404
        for role in MODERATORS:
            response = auth_client(make_user(role)).post(_alert_url(alert), {"text": "a"})
            assert response.status_code == 400
            assert response.json()["detail"] == [ALERT_NOT_PUBLIC_ERROR]
        assert Comment.objects.count() == 0

    def test_service_checks_the_alert_again(self):
        """La alerta pudo resolverse después de que la vista la leyó."""
        alert = AlertFactory()
        Alert.objects.filter(pk=alert.pk).update(status=Alert.Status.RESOLVED)

        with pytest.raises(ValidationError):
            create_comment(actor=UserFactory(), text="Hola", alert=alert)

    def test_not_visible_news_returns_404(self):
        news = NewsFactory(is_active=False)

        response = auth_client(make_user(RoleCode.ADMIN)).post(_news_url(news), {"text": "a"})

        assert response.status_code == 404


class TestDisplayName:
    @pytest.mark.parametrize(
        ("role", "first_name", "last_name", "expected"),
        [
            (RoleCode.MEMBER, "Carla", "martínez", "Carla M."),
            (RoleCode.MEMBER, "Veterinaria Pasteur", "", "Veterinaria Pasteur"),
            (RoleCode.VERIFIED_SHELTER, "Refugio Patitas", "Río Cuarto", None),
        ],
    )
    def test_short_name(self, role, first_name, last_name, expected):
        user = make_user(role, first_name=first_name, last_name=last_name)

        assert get_author_display_name(user) == (expected or f"{first_name} {last_name}")


class TestAlertCounter:
    def test_counts_only_visible_comments_everywhere(self):
        alert = AlertFactory()
        CommentFactory.create_batch(2, alert=alert)
        CommentFactory(alert=alert, is_active=False)
        make_hidden_comment(alert=alert)
        CommentFactory(alert=alert, author=UserFactory(is_active=False))
        staff = make_user(RoleCode.STAFF)

        for client, name in (
            (APIClient(), "alert-list-create"),
            (auth_client(alert.published_by), "alert-mine"),
            (auth_client(staff), "alert-moderation"),
        ):
            body = client.get(reverse(f"alerts:{name}")).json()
            assert body["count"] == 1
            assert body["results"][0]["comments_count"] == 2
        detail = APIClient().get(reverse("alerts:alert-detail", args=[alert.pk])).json()
        assert detail["comments_count"] == 2

    def test_list_has_no_query_per_alert(self, django_assert_num_queries):
        for alert in AlertFactory.create_batch(3):
            CommentFactory(alert=alert)

        with django_assert_num_queries(2):
            APIClient().get(reverse("alerts:alert-list-create"))
