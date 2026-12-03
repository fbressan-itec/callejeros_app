"""Tests de la moderación de comentarios: lista y ocultar (BK-10c)."""

import pytest
from django.http import Http404
from django.urls import reverse
from rest_framework.exceptions import PermissionDenied
from rest_framework.test import APIClient

from apps.alerts.tests.factories import AlertFactory
from apps.comments.models import Comment
from apps.comments.services import (
    ALREADY_HIDDEN_ERROR,
    DEFAULT_HIDDEN_REASON,
    HIDDEN_REASON_TOO_LONG_ERROR,
    INVALID_HIDDEN_FILTER_ERROR,
    INVALID_TARGET_FILTER_ERROR,
    MAX_HIDDEN_REASON_LENGTH,
    get_moderation_queryset,
    hide_comment,
)
from apps.comments.tests.factories import (
    CommentFactory,
    NewsCommentFactory,
    auth_client,
    make_hidden_comment,
)
from apps.news.tests.factories import make_user
from apps.users.models import RoleCode
from apps.users.tests.factories import UserFactory

pytestmark = pytest.mark.django_db

LIST_URL = reverse("comments:comment-moderation")
MODERATORS = [RoleCode.STAFF, RoleCode.ADMIN]
OTHERS = [RoleCode.MEMBER, RoleCode.VERIFIED_SHELTER]


def _hide_url(comment) -> str:
    return reverse("comments:comment-hide", args=[comment.pk])


def _list(**params):
    return auth_client(make_user(RoleCode.STAFF)).get(LIST_URL, params)


def _ids(response) -> list[int]:
    assert response.status_code == 200
    return [item["id"] for item in response.json()["results"]]


def _hide(comment, actor=None, **payload):
    actor = actor or make_user(RoleCode.STAFF)
    return auth_client(actor).post(_hide_url(comment), payload, format="json")


class TestPermissions:
    @pytest.mark.parametrize("role", MODERATORS)
    def test_staff_and_admin_moderate(self, role):
        user = make_user(role)

        assert auth_client(user).get(LIST_URL).status_code == 200
        assert _hide(CommentFactory(), user).status_code == 200

    @pytest.mark.parametrize("role", OTHERS)
    def test_other_roles_are_forbidden(self, role):
        user, comment = make_user(role), CommentFactory()

        assert auth_client(user).get(LIST_URL).status_code == 403
        assert _hide(comment, user).status_code == 403
        with pytest.raises(PermissionDenied):
            get_moderation_queryset(actor=user)
        with pytest.raises(PermissionDenied):
            hide_comment(comment_id=comment.pk, actor=user)
        comment.refresh_from_db()
        assert comment.is_hidden is False

    def test_requires_session(self):
        assert APIClient().get(LIST_URL).status_code == 401
        assert APIClient().post(_hide_url(CommentFactory())).status_code == 401


class TestList:
    def test_newest_first_with_hidden_and_inactive_authors(self):
        first = CommentFactory()
        second = make_hidden_comment()
        third = NewsCommentFactory(author=UserFactory(is_active=False))
        fourth = CommentFactory(alert=AlertFactory(is_hidden=True))

        response = _list()

        assert _ids(response) == [fourth.pk, third.pk, second.pk, first.pk]
        assert response.json()["results"][1]["author"]["is_active"] is False

    def test_skips_deleted_comments_and_deleted_targets(self):
        CommentFactory(is_active=False)
        CommentFactory(alert=AlertFactory(is_active=False))
        NewsCommentFactory(news__is_active=False)

        assert _ids(_list()) == []

    def test_filters(self):
        visible = CommentFactory()
        hidden = make_hidden_comment()
        news = NewsCommentFactory()

        assert _ids(_list(hidden="true")) == [hidden.pk]
        assert _ids(_list(hidden="false")) == [news.pk, visible.pk]
        assert _ids(_list(target="alert")) == [hidden.pk, visible.pk]
        assert _ids(_list(target="news")) == [news.pk]
        assert _ids(_list(target="alert", hidden="false")) == [visible.pk]

    def test_invalid_filters(self):
        response = _list(hidden="quizas", target="pet")

        assert response.status_code == 400
        assert response.json()["hidden"] == [INVALID_HIDDEN_FILTER_ERROR]
        assert response.json()["target"] == [INVALID_TARGET_FILTER_ERROR]

    def test_shows_the_target_and_the_moderation(self):
        hidden = make_hidden_comment()
        news = NewsCommentFactory()

        on_news, on_alert = _list().json()["results"]

        assert on_news["news"] == {"id": news.news_id, "title": news.news.title}
        assert on_news["alert"] is None
        assert on_news["hidden_by"] is None
        assert on_alert["alert"] == {"id": hidden.alert_id, "title": hidden.alert.title}
        assert on_alert["hidden_by"]["id"] == hidden.hidden_by_id
        assert on_alert["hidden_reason"] == hidden.hidden_reason
        assert "email" not in on_alert["author"]

    def test_paginates_without_a_query_per_comment(self, django_assert_num_queries):
        CommentFactory.create_batch(7)
        for _ in range(6):
            make_hidden_comment()
        client = auth_client(make_user(RoleCode.STAFF))

        with django_assert_num_queries(2):
            body = client.get(LIST_URL).json()

        assert body["count"] == 13
        assert len(body["results"]) == 12


class TestHide:
    @pytest.mark.parametrize("factory", [CommentFactory, NewsCommentFactory])
    def test_saves_who_when_and_why(self, factory):
        comment, staff = factory(), make_user(RoleCode.STAFF)

        response = _hide(comment, staff, reason="  Es publicidad.  ")

        assert response.status_code == 200
        comment.refresh_from_db()
        assert comment.is_hidden is True
        assert comment.hidden_by == staff
        assert comment.hidden_at is not None
        assert comment.hidden_reason == response.json()["hidden_reason"] == "Es publicidad."
        assert comment.is_active is True

    @pytest.mark.parametrize("payload", [{}, {"reason": "   "}])
    def test_generic_reason_when_empty(self, payload):
        comment = CommentFactory()

        _hide(comment, **payload)

        comment.refresh_from_db()
        assert comment.hidden_reason == DEFAULT_HIDDEN_REASON

    def test_reason_too_long(self):
        comment = CommentFactory()

        response = _hide(comment, reason="a" * (MAX_HIDDEN_REASON_LENGTH + 1))

        assert response.status_code == 400
        assert response.json()["reason"] == [HIDDEN_REASON_TOO_LONG_ERROR]

    def test_hiding_is_final_and_keeps_the_first_reason(self):
        comment = make_hidden_comment()

        response = _hide(comment, reason="Otro")

        assert response.status_code == 400
        assert response.json()["detail"] == [ALREADY_HIDDEN_ERROR]
        comment.refresh_from_db()
        assert comment.hidden_reason == "No corresponde."

    def test_disappears_for_everyone_and_from_the_counter(self):
        comment = CommentFactory()
        alert_id = comment.alert_id
        _hide(comment)

        for client in (
            APIClient(),
            auth_client(comment.author),
            auth_client(make_user(RoleCode.ADMIN)),
        ):
            body = client.get(reverse("comments:alert-comments", args=[alert_id])).json()
            assert body["count"] == 0
        alert = APIClient().get(reverse("alerts:alert-detail", args=[alert_id])).json()
        assert alert["comments_count"] == 0

    @pytest.mark.parametrize("author_role", [*OTHERS, *MODERATORS])
    def test_staff_hides_comments_of_any_role(self, author_role):
        assert _hide(CommentFactory(author=make_user(author_role))).status_code == 200

    def test_staff_can_hide_the_own_comment(self):
        staff = make_user(RoleCode.STAFF)

        assert _hide(CommentFactory(author=staff), staff).status_code == 200

    def test_deleted_or_missing_returns_404(self):
        for comment in (
            CommentFactory(is_active=False),
            CommentFactory(alert=AlertFactory(is_active=False)),
            NewsCommentFactory(news__is_active=False),
        ):
            assert _hide(comment).status_code == 404
        with pytest.raises(Http404):
            hide_comment(comment_id=999999, actor=make_user(RoleCode.STAFF))
        assert Comment.objects.filter(is_hidden=True).count() == 0
