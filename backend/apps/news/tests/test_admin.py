"""Tests de la configuración de Django Admin para `apps.news`."""

import pytest
from django.contrib import admin
from django.test import RequestFactory

from apps.news.models import News
from apps.news.tests.factories import make_user
from apps.users.models import RoleCode

pytestmark = pytest.mark.django_db


def test_registered_without_physical_delete():
    model_admin = admin.site._registry[News]
    request = RequestFactory().get("/admin/news/news/")
    request.user = make_user(RoleCode.ADMIN)

    assert model_admin.has_delete_permission(request) is False
    actions = model_admin.get_actions(request)
    assert "delete_selected" not in actions
    assert "deactivate_selected" in actions
