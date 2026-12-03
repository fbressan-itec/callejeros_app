"""Tests de los avisos de comentarios (BK-10d), de punta a punta por la API."""

import pytest
from django.urls import reverse

from apps.alerts.tests.factories import AlertFactory
from apps.comments.services import DEFAULT_HIDDEN_REASON
from apps.comments.tests.factories import CommentFactory, NewsCommentFactory, auth_client
from apps.news.tests.factories import NewsFactory, make_user
from apps.notifications.models import Notification
from apps.users.models import RoleCode
from apps.users.tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def _comment(alert, actor=None):
    response = auth_client(actor or UserFactory()).post(
        reverse("comments:alert-comments", args=[alert.pk]), {"text": "Lo vi"}, format="json"
    )
    assert response.status_code == 201
    return response


def _hide(comment, actor=None, reason=""):
    response = auth_client(actor or make_user(RoleCode.STAFF)).post(
        reverse("comments:comment-hide", args=[comment.pk]), {"reason": reason}, format="json"
    )
    assert response.status_code == 200


def _turn_off_preference(user):
    user.preferences.notify_requests_and_posts = False
    user.preferences.save()


class TestAlertCommented:
    def test_the_publisher_is_notified(self):
        alert = AlertFactory(title="Perro en Plaza Roca")

        _comment(alert)

        notification = Notification.objects.get()
        assert notification.recipient == alert.published_by
        assert notification.title == "Hay comentarios nuevos en tu alerta «Perro en Plaza Roca»"
        assert notification.tag == Notification.Tag.POST
        assert notification.link == f"/alertas/{alert.pk}"

    def test_one_unread_notification_per_alert(self):
        publisher = UserFactory()
        alert, other = AlertFactory.create_batch(2, title="Igual", published_by=publisher)

        _comment(alert)
        _comment(alert)
        _comment(other)
        assert Notification.objects.count() == 2

        Notification.objects.update(is_read=True)
        _comment(alert)
        assert Notification.objects.count() == 3

    def test_commenting_the_own_alert_does_not_notify(self):
        alert = AlertFactory()

        _comment(alert, alert.published_by)

        assert Notification.objects.count() == 0

    def test_respects_the_preference(self):
        alert = AlertFactory()
        _turn_off_preference(alert.published_by)

        _comment(alert)

        assert Notification.objects.count() == 0

    def test_comments_on_news_and_edits_do_not_notify(self):
        news, comment = NewsFactory(), CommentFactory()
        client = auth_client(comment.author)

        client.post(reverse("comments:news-comments", args=[news.pk]), {"text": "Hola"})
        client.patch(
            reverse("comments:comment-detail", args=[comment.pk]), {"text": "Hola"}, format="json"
        )

        assert Notification.objects.count() == 0


class TestCommentHidden:
    @pytest.mark.parametrize("factory", [CommentFactory, NewsCommentFactory])
    def test_the_author_is_notified_with_the_reason_but_not_who(self, factory):
        comment = factory()
        target = comment.alert or comment.news
        section = "alertas" if comment.alert else "noticias"
        staff = make_user(RoleCode.STAFF, first_name="Nombredelstaff")

        _hide(comment, staff, "Es publicidad.")

        notification = Notification.objects.get()
        assert notification.recipient == comment.author
        assert notification.title == f"Ocultamos tu comentario en «{target.title}»"
        assert notification.text == "Motivo: Es publicidad. Ya no se ve en la página."
        assert notification.tag == Notification.Tag.POST
        assert notification.link == f"/{section}/{target.pk}"
        assert staff.first_name not in notification.title + notification.text

    def test_generic_reason(self):
        _hide(CommentFactory())

        assert DEFAULT_HIDDEN_REASON in Notification.objects.get().text

    def test_hiding_the_own_comment_does_not_notify(self):
        staff = make_user(RoleCode.STAFF)

        _hide(CommentFactory(author=staff), staff)

        assert Notification.objects.count() == 0

    def test_respects_the_preference_and_inactive_authors(self):
        comment = CommentFactory()
        _turn_off_preference(comment.author)

        _hide(comment)
        _hide(CommentFactory(author=UserFactory(is_active=False)))

        assert Notification.objects.count() == 0
