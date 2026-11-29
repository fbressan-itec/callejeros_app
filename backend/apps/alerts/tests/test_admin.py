"""Tests de la configuración de Django Admin para `apps.alerts`."""

import pytest
from django.contrib import admin
from django.test import RequestFactory

from apps.alerts.models import Alert
from apps.users.models import RoleCode
from apps.users.tests.factories import RoleFactory, UserFactory

pytestmark = pytest.mark.django_db


class TestAlertAdmin:
    def test_registered_without_physical_delete(self):
        model_admin = admin.site._registry[Alert]
        request = RequestFactory().get("/admin/alerts/alert/")
        request.user = UserFactory(role=RoleFactory(code=RoleCode.ADMIN))

        assert model_admin.has_delete_permission(request) is False
        actions = model_admin.get_actions(request)
        assert "delete_selected" not in actions
        assert "deactivate_selected" in actions

    def test_moderation_fields_are_read_only(self):
        readonly = admin.site._registry[Alert].readonly_fields

        for field in ("status", "resolved_by", "resolved_at", "is_hidden", "hidden_by"):
            assert field in readonly
