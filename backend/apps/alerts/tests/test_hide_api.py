"""Tests de ocultar una alerta (`POST /api/alerts/{id}/hide/`, BK-09c)."""

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.alerts.models import Alert
from apps.alerts.services import (
    ALREADY_HIDDEN_ERROR,
    DEFAULT_HIDDEN_REASON,
    HIDDEN_REASON_TOO_LONG_ERROR,
    get_map_alerts_queryset,
    get_public_alerts_queryset,
)
from apps.alerts.tests.factories import AlertFactory
from apps.users.models import RoleCode
from apps.users.tests.factories import RoleFactory, UserFactory

pytestmark = pytest.mark.django_db


def _url(alert: Alert) -> str:
    return reverse("alerts:alert-hide", args=[alert.id])


def _user(role_code: str):
    return UserFactory(role=RoleFactory(code=role_code))


def _auth_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


class TestHideAlert:
    @pytest.mark.parametrize("role_code", [RoleCode.STAFF, RoleCode.ADMIN])
    def test_staff_and_admin_hide_with_reason(self, role_code):
        alert = AlertFactory()
        moderator = _user(role_code)

        response = _auth_client(moderator).post(
            _url(alert), {"reason": "  La foto no muestra al animal.  "}, format="json"
        )

        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["is_hidden"] is True
        assert body["hidden_reason"] == "La foto no muestra al animal."
        alert.refresh_from_db()
        assert alert.hidden_by == moderator
        assert alert.hidden_at is not None

    def test_hidden_alert_leaves_public_list_map_and_detail(self):
        alert = AlertFactory()

        _auth_client(_user(RoleCode.STAFF)).post(_url(alert), {}, format="json")

        assert not get_public_alerts_queryset().filter(pk=alert.pk).exists()
        assert not get_map_alerts_queryset().filter(pk=alert.pk).exists()
        detail = reverse("alerts:alert-detail", args=[alert.id])
        assert APIClient().get(detail).status_code == status.HTTP_404_NOT_FOUND

    def test_author_still_sees_it_with_the_reason(self):
        alert = AlertFactory()
        _auth_client(_user(RoleCode.STAFF)).post(
            _url(alert), {"reason": "Datos falsos."}, format="json"
        )

        item = _auth_client(alert.published_by).get(reverse("alerts:alert-mine")).json()
        result = item["results"][0]

        assert result["is_hidden"] is True
        assert result["hidden_reason"] == "Datos falsos."

    def test_without_reason_saves_the_generic_one(self):
        alert = AlertFactory()

        _auth_client(_user(RoleCode.STAFF)).post(_url(alert), {"reason": "   "}, format="json")

        alert.refresh_from_db()
        assert alert.hidden_reason == DEFAULT_HIDDEN_REASON

    def test_reason_max_length(self):
        alert = AlertFactory()

        response = _auth_client(_user(RoleCode.STAFF)).post(
            _url(alert), {"reason": "x" * 256}, format="json"
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["reason"] == [HIDDEN_REASON_TOO_LONG_ERROR]

    def test_hiding_is_final(self):
        alert = AlertFactory()
        client = _auth_client(_user(RoleCode.STAFF))
        client.post(_url(alert), {}, format="json")

        response = client.post(_url(alert), {}, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["detail"] == [ALREADY_HIDDEN_ERROR]

    def test_resolved_alert_can_be_hidden(self):
        staff = _user(RoleCode.STAFF)
        alert = AlertFactory(
            status=Alert.Status.RESOLVED, resolved_by=staff, resolved_at=timezone.now()
        )

        response = _auth_client(staff).post(_url(alert), {}, format="json")

        assert response.status_code == status.HTTP_200_OK

    @pytest.mark.parametrize("role_code", [RoleCode.MEMBER, RoleCode.VERIFIED_SHELTER])
    def test_members_and_shelters_get_403_even_on_their_own(self, role_code):
        author = _user(role_code)
        alert = AlertFactory(published_by=author)

        response = _auth_client(author).post(_url(alert), {}, format="json")

        assert response.status_code == status.HTTP_403_FORBIDDEN
        alert.refresh_from_db()
        assert alert.is_hidden is False

    def test_visitor_gets_401(self):
        response = APIClient().post(_url(AlertFactory()), {}, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_deleted_alert_is_404(self):
        alert = AlertFactory()
        alert.deactivate()

        response = _auth_client(_user(RoleCode.STAFF)).post(_url(alert), {}, format="json")

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_schema_documents_endpoint(self):
        paths = APIClient().get("/api/schema/", HTTP_ACCEPT="application/json").json()["paths"]

        assert paths["/api/alerts/{alert_id}/hide/"]["post"]["tags"] == ["Alertas"]
