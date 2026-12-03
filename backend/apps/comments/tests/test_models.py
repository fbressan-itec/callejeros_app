"""Tests del modelo de comentarios y de su admin."""

import pytest
from django.contrib import admin
from django.db import IntegrityError, transaction
from django.test import RequestFactory

from apps.alerts.tests.factories import AlertFactory
from apps.comments.models import Comment
from apps.comments.tests.factories import CommentFactory, NewsCommentFactory
from apps.news.tests.factories import NewsFactory, make_user
from apps.users.models import RoleCode
from apps.users.tests.factories import UserFactory

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("both", [True, False])
def test_belongs_to_exactly_one_alert_or_news(both):
    target = {"alert": AlertFactory(), "news": NewsFactory()} if both else {}
    author = UserFactory()

    with pytest.raises(IntegrityError), transaction.atomic():
        Comment.objects.create(author=author, text="Hola", **target)


def test_accepts_an_alert_or_a_news():
    CommentFactory().full_clean()
    NewsCommentFactory().full_clean()

    assert Comment.objects.count() == 2


def test_admin_only_reads_deactivates_and_reactivates():
    model_admin = admin.site._registry[Comment]
    request = RequestFactory().get("/admin/comments/comment/")
    request.user = make_user(RoleCode.ADMIN)
    editable = {field.name for field in Comment._meta.fields if field.name not in ("id",)} - set(
        model_admin.readonly_fields
    )

    assert editable == set()
    assert model_admin.has_add_permission(request) is False
    assert model_admin.has_delete_permission(request) is False
    assert set(model_admin.get_actions(request)) == {
        "deactivate_selected",
        "reactivate_selected",
    }
