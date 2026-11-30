"""Tests de marcar una alerta como resuelta (`POST /api/alerts/{id}/resolve/`, BK-09b)."""

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.alerts.models import Alert
from apps.alerts.services import (
    ALREADY_RESOLVED_ERROR,
    HIDDEN_NOT_RESOLVABLE_ERROR,
    get_map_alerts_queryset,
    get_public_alerts_queryset,
)
from apps.alerts.tests.factories import AlertFactory
from apps.users.models import RoleCode
from apps.users.tests.factories import RoleFactory, UserFactory

pytestmark = pytest.mark.django_db


def _url(alert: Alert) -> str:
    return reverse("alerts:alert-resolve", args=[alert.id])


def _auth_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


class TestResolveAlert:
    def test_author_resolves_and_it_leaves_the_map_and_default_list(self):
        alert = AlertFactory()

        response = _auth_client(alert.published_by).post(_url(alert))

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["status"] == "resolved"
        assert response.json()["resolved_at"] is not None
        alert.refresh_from_db()
        assert alert.status == Alert.Status.RESOLVED
        assert alert.resolved_by == alert.published_by
        assert not get_map_alerts_queryset().filter(pk=alert.pk).exists()
        assert not get_public_alerts_queryset().filter(pk=alert.pk).exists()
        assert get_public_alerts_queryset(status="resolved").filter(pk=alert.pk).exists()

    @pytest.mark.parametrize("role_code", [RoleCode.STAFF, RoleCode.ADMIN])
    def test_staff_and_admin_can_resolve_any_alert(self, role_code):
        alert = AlertFactory()
        moderator = UserFactory(role=RoleFactory(code=role_code))

        response = _auth_client(moderator).post(_url(alert))

        assert response.status_code == status.HTTP_200_OK
        alert.refresh_from_db()
        assert alert.resolved_by == moderator

    @pytest.mark.parametrize("role_code", [RoleCode.MEMBER, RoleCode.VERIFIED_SHELTER])
    def test_other_members_and_shelters_get_403(self, role_code):
        alert = AlertFactory()

        response = _auth_client(UserFactory(role=RoleFactory(code=role_code))).post(_url(alert))

        assert response.status_code == status.HTTP_403_FORBIDDEN
        alert.refresh_from_db()
        assert alert.status == Alert.Status.OPEN

    def test_visitor_gets_401(self):
        assert APIClient().post(_url(AlertFactory())).status_code == status.HTTP_401_UNAUTHORIZED

    def test_resolved_is_final(self):
        alert = AlertFactory()
        _auth_client(alert.published_by).post(_url(alert))

        response = _auth_client(alert.published_by).post(_url(alert))

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["detail"] == [ALREADY_RESOLVED_ERROR]

    def test_hidden_alert_cannot_be_resolved(self):
        alert = AlertFactory(
            is_hidden=True,
            hidden_by=UserFactory(role=RoleFactory(code=RoleCode.STAFF)),
            hidden_reason="Contenido que no corresponde.",
            hidden_at=timezone.now(),
        )

        response = _auth_client(alert.published_by).post(_url(alert))

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["detail"] == [HIDDEN_NOT_RESOLVABLE_ERROR]

    def test_deleted_alert_is_404(self):
        alert = AlertFactory()
        alert.deactivate()

        response = _auth_client(alert.published_by).post(_url(alert))

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_schema_documents_endpoint(self):
        paths = APIClient().get("/api/schema/", HTTP_ACCEPT="application/json").json()["paths"]

        assert paths["/api/alerts/{alert_id}/resolve/"]["post"]["tags"] == ["Alertas"]
