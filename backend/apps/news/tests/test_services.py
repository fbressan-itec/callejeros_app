"""Tests de los servicios de noticias: el permiso se repite en la capa de negocio."""

import pytest
from django.contrib.auth.models import AnonymousUser
from rest_framework.exceptions import PermissionDenied

from apps.news.models import News
from apps.news.services import create_news
from apps.news.tests.factories import make_user
from apps.users.models import RoleCode

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "get_actor",
    [
        AnonymousUser,
        lambda: make_user(RoleCode.MEMBER),
        lambda: make_user(RoleCode.STAFF, is_active=False),
    ],
)
def test_create_news_rejects_actor_without_permission(get_actor):
    with pytest.raises(PermissionDenied):
        create_news(actor=get_actor(), data={}, photo=None)

    assert not News.objects.exists()
