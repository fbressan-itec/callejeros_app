"""Tests de quién y cuándo dio de baja una noticia (BK-13d)."""

import pytest
from django.contrib import admin
from django.test import Client, RequestFactory
from django.urls import reverse
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.news.models import News
from apps.news.services import reactivate_news
from apps.news.tests.factories import NewsFactory, make_user
from apps.users.models import RoleCode

pytestmark = pytest.mark.django_db

CHANGELIST_URL = reverse("admin:news_news_changelist")


def _delete(user, news):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return client.delete(reverse("news:news-detail", args=[news.pk]))


def _admin_action(user, action, news):
    client = Client()
    client.force_login(user)
    return client.post(CHANGELIST_URL, {"action": action, "_selected_action": [news.pk]})


def _deactivated_news(user) -> News:
    news = NewsFactory()
    assert _delete(user, news).status_code == 204
    news.refresh_from_db()
    return news


def test_active_news_has_no_deactivation_data():
    news = NewsFactory()

    assert news.deactivated_by is None
    assert news.deactivated_at is None


@pytest.mark.parametrize("by_author", [True, False])
def test_api_saves_who_and_when(by_author):
    news = NewsFactory()
    actor = news.author if by_author else make_user(RoleCode.ADMIN)
    before = timezone.now()

    assert _delete(actor, news).status_code == 204

    news.refresh_from_db()
    assert news.is_active is False
    assert news.deactivated_by == actor
    assert before <= news.deactivated_at <= timezone.now()


def test_rejected_deletion_saves_nothing():
    news = NewsFactory()

    assert _delete(make_user(RoleCode.VERIFIED_SHELTER), news).status_code == 403

    news.refresh_from_db()
    assert news.deactivated_by is None
    assert news.deactivated_at is None


def test_api_does_not_show_deactivation_data():
    news = NewsFactory()

    body = APIClient().get(reverse("news:news-detail", args=[news.pk])).json()

    assert not {"deactivated_by", "deactivated_at", "is_active"} & set(body)


class TestDjangoAdmin:
    def test_deactivate_action_saves_who_and_when(self):
        news = NewsFactory()
        actor = make_user(RoleCode.ADMIN)

        assert _admin_action(actor, "deactivate_selected", news).status_code == 302

        news.refresh_from_db()
        assert news.is_active is False
        assert news.deactivated_by == actor
        assert news.deactivated_at is not None

    def test_deactivate_again_keeps_the_original_data(self):
        first = make_user(RoleCode.STAFF)
        news = _deactivated_news(first)
        original_date = news.deactivated_at

        _admin_action(make_user(RoleCode.ADMIN), "deactivate_selected", news)

        news.refresh_from_db()
        assert news.deactivated_by == first
        assert news.deactivated_at == original_date

    def test_reactivate_action_clears_the_data(self):
        news = _deactivated_news(make_user(RoleCode.STAFF))

        _admin_action(make_user(RoleCode.ADMIN), "reactivate_selected", news)

        news.refresh_from_db()
        assert news.is_active is True
        assert news.deactivated_by is None
        assert news.deactivated_at is None

    def test_data_is_read_only(self):
        request = RequestFactory().get(CHANGELIST_URL)
        request.user = make_user(RoleCode.ADMIN)

        readonly = admin.site._registry[News].get_readonly_fields(request)

        assert {"is_active", "deactivated_by", "deactivated_at"} <= set(readonly)


@pytest.mark.parametrize("role", [RoleCode.MEMBER, RoleCode.VERIFIED_SHELTER])
def test_only_staff_and_admin_reactivate(role):
    news = _deactivated_news(make_user(RoleCode.STAFF))

    with pytest.raises(PermissionDenied):
        reactivate_news(news=news, actor=make_user(role))
