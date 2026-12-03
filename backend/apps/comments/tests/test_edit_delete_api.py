"""Tests de editar y borrar comentarios propios (BK-10b)."""

import pytest
from django.http import Http404
from django.urls import reverse
from rest_framework.exceptions import PermissionDenied
from rest_framework.test import APIClient

from apps.alerts.models import Alert
from apps.alerts.tests.factories import AlertFactory
from apps.comments.models import Comment
from apps.comments.services import (
    ALERT_NOT_PUBLIC_ERROR,
    ALERT_RESOLVED_ERROR,
    MAX_TEXT_LENGTH,
    NOT_AUTHOR_ERROR,
    TEXT_REQUIRED_ERROR,
    TEXT_TOO_LONG_ERROR,
    delete_comment,
    update_comment,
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

MODERATORS = [RoleCode.STAFF, RoleCode.ADMIN]
BOTH_FACTORIES = [CommentFactory, NewsCommentFactory]


def _url(comment) -> str:
    return reverse("comments:comment-detail", args=[comment.pk])


def _patch(user, comment, **payload):
    return auth_client(user).patch(_url(comment), payload or {"text": "Nuevo"}, format="json")


def _delete(user, comment):
    return auth_client(user).delete(_url(comment))


class TestUpdate:
    @pytest.mark.parametrize("factory", BOTH_FACTORIES)
    def test_the_author_edits_the_text(self, factory):
        comment = factory()

        response = _patch(comment.author, comment, text="  Corregido  ")

        assert response.status_code == 200
        assert response.json()["text"] == "Corregido"
        comment.refresh_from_db()
        assert comment.text == "Corregido"

    @pytest.mark.parametrize(
        ("text", "error"),
        [("  ", TEXT_REQUIRED_ERROR), ("a" * (MAX_TEXT_LENGTH + 1), TEXT_TOO_LONG_ERROR)],
    )
    def test_validates_the_text(self, text, error):
        comment = CommentFactory()

        response = _patch(comment.author, comment, text=text)

        assert response.status_code == 400
        assert response.json()["text"] == [error]

    def test_only_the_text_changes(self):
        comment = CommentFactory()
        original_alert = comment.alert_id

        _patch(
            comment.author,
            comment,
            text="Nuevo",
            alert=AlertFactory().pk,
            author=999,
            is_hidden=True,
        )

        comment.refresh_from_db()
        assert comment.alert_id == original_alert
        assert comment.author_id != 999
        assert comment.is_hidden is False

    def test_resolved_alert_does_not_allow_editing(self):
        comment = CommentFactory(alert=AlertFactory(status=Alert.Status.RESOLVED))

        response = _patch(comment.author, comment)

        assert response.status_code == 400
        assert response.json()["detail"] == [ALERT_RESOLVED_ERROR]

    @pytest.mark.parametrize("role", MODERATORS)
    def test_hidden_alert_does_not_allow_editing_even_to_moderators(self, role):
        comment = CommentFactory(author=make_user(role), alert=AlertFactory(is_hidden=True))

        response = _patch(comment.author, comment)

        assert response.status_code == 400
        assert response.json()["detail"] == [ALERT_NOT_PUBLIC_ERROR]


class TestDelete:
    @pytest.mark.parametrize("factory", BOTH_FACTORIES)
    def test_the_author_deletes_with_soft_delete(self, factory):
        comment = factory()

        assert _delete(comment.author, comment).status_code == 204

        comment.refresh_from_db()
        assert comment.is_active is False
        assert _delete(comment.author, comment).status_code == 404

    def test_can_delete_on_a_resolved_alert(self):
        comment = CommentFactory(alert=AlertFactory(status=Alert.Status.RESOLVED))

        assert _delete(comment.author, comment).status_code == 204

    @pytest.mark.parametrize("role", MODERATORS)
    def test_moderators_can_delete_their_own_on_a_hidden_alert(self, role):
        comment = CommentFactory(author=make_user(role), alert=AlertFactory(is_hidden=True))

        assert _delete(comment.author, comment).status_code == 204


class TestPermissions:
    @pytest.mark.parametrize("action", [_patch, _delete])
    @pytest.mark.parametrize("role", [RoleCode.MEMBER, RoleCode.VERIFIED_SHELTER, *MODERATORS])
    def test_nobody_else_edits_or_deletes(self, action, role):
        comment = CommentFactory()

        response = action(make_user(role), comment)

        assert response.status_code == 403
        assert response.json()["detail"] == NOT_AUTHOR_ERROR
        comment.refresh_from_db()
        assert comment.is_active is True

    def test_requires_session(self):
        url = _url(CommentFactory())

        assert APIClient().patch(url, {"text": "a"}).status_code == 401
        assert APIClient().delete(url).status_code == 401

    @pytest.mark.parametrize("action", [_patch, _delete])
    def test_hidden_comment_stays_as_staff_left_it(self, action):
        comment = make_hidden_comment()

        assert action(comment.author, comment).status_code == 404

        comment.refresh_from_db()
        assert comment.is_active is True

    @pytest.mark.parametrize("action", [_patch, _delete])
    def test_not_visible_targets_return_404(self, action):
        hidden_alert = CommentFactory(alert=AlertFactory(is_hidden=True))
        deleted_alert = CommentFactory(alert=AlertFactory(is_active=False))
        deleted_news = NewsCommentFactory(news__is_active=False)

        for comment in (hidden_alert, deleted_alert, deleted_news):
            assert action(comment.author, comment).status_code == 404

    @pytest.mark.parametrize(
        "action", [delete_comment, lambda **kwargs: update_comment(text="a", **kwargs)]
    )
    def test_services_repeat_the_checks(self, action):
        comment = CommentFactory()
        with pytest.raises(PermissionDenied):
            action(comment=comment, actor=UserFactory())
        with pytest.raises(PermissionDenied):
            action(comment=comment, actor=UserFactory(is_active=False))

        # Staff lo ocultó después de que la vista lo leyó.
        Comment.objects.filter(pk=comment.pk).update(is_hidden=True)
        with pytest.raises(Http404):
            action(comment=comment, actor=comment.author)
