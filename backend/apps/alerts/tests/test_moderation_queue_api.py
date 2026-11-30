"""Tests de la cola de moderación de alertas (`GET /api/alerts/moderation/`, BK-09c)."""

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.alerts.models import Alert
from apps.alerts.services import INVALID_HIDDEN_FILTER_ERROR
from apps.alerts.tests.factories import AlertFactory
from apps.users.models import RoleCode
from apps.users.tests.factories import RoleFactory, UserFactory

pytestmark = pytest.mark.django_db

QUEUE_URL = reverse("alerts:alert-moderation")


def _user(role_code: str):
    return UserFactory(role=RoleFactory(code=role_code))


def _auth_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _ids(response) -> list[int]:
    return [item["id"] for item in response.json()["results"]]


class TestModerationQueue:
    @pytest.mark.parametrize("role_code", [RoleCode.STAFF, RoleCode.ADMIN])
    def test_staff_and_admin_see_every_alert_not_deleted(self, role_code):
        staff = _user(RoleCode.STAFF)
        open_alert = AlertFactory()
        resolved = AlertFactory(
            status=Alert.Status.RESOLVED, resolved_by=staff, resolved_at=timezone.now()
        )
        hidden = AlertFactory(
            is_hidden=True, hidden_by=staff, hidden_reason="Spam.", hidden_at=timezone.now()
        )
        inactive_author = AlertFactory(published_by=UserFactory(is_active=False))
        deleted = AlertFactory()
        deleted.deactivate()

        response = _auth_client(_user(role_code)).get(QUEUE_URL)

        assert response.status_code == status.HTTP_200_OK
        assert set(_ids(response)) == {
            open_alert.id,
            resolved.id,
            hidden.id,
            inactive_author.id,
        }

    @pytest.mark.parametrize("role_code", [RoleCode.MEMBER, RoleCode.VERIFIED_SHELTER])
    def test_members_and_shelters_get_403(self, role_code):
        response = _auth_client(_user(role_code)).get(QUEUE_URL)

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_visitor_gets_401(self):
        assert APIClient().get(QUEUE_URL).status_code == status.HTTP_401_UNAUTHORIZED

    def test_shows_moderation_data(self):
        staff = _user(RoleCode.STAFF)
        AlertFactory(
            is_hidden=True,
            hidden_by=staff,
            hidden_reason="La foto no muestra al animal.",
            hidden_at=timezone.now(),
            published_by=UserFactory(is_active=False),
        )

        item = _auth_client(staff).get(QUEUE_URL).json()["results"][0]

        assert item["is_hidden"] is True
        assert item["hidden_reason"] == "La foto no muestra al animal."
        assert item["hidden_by"]["id"] == staff.id
        assert item["hidden_at"] is not None
        assert item["author_is_active"] is False

    def test_filters_by_hidden_status_and_situation(self):
        staff = _user(RoleCode.STAFF)
        hidden = AlertFactory(
            is_hidden=True, hidden_by=staff, hidden_reason="Spam.", hidden_at=timezone.now()
        )
        emergency = AlertFactory(situation=Alert.Situation.EMERGENCY)
        resolved = AlertFactory(
            status=Alert.Status.RESOLVED, resolved_by=staff, resolved_at=timezone.now()
        )
        client = _auth_client(staff)

        assert _ids(client.get(QUEUE_URL, {"hidden": "true"})) == [hidden.id]
        assert hidden.id not in _ids(client.get(QUEUE_URL, {"hidden": "false"}))
        assert _ids(client.get(QUEUE_URL, {"situation": "emergency"})) == [emergency.id]
        assert _ids(client.get(QUEUE_URL, {"status": "resolved"})) == [resolved.id]

    @pytest.mark.parametrize(
        ("params", "field"),
        [({"hidden": "quizas"}, "hidden"), ({"status": "closed"}, "status")],
    )
    def test_invalid_filters_return_400(self, params, field):
        response = _auth_client(_user(RoleCode.STAFF)).get(QUEUE_URL, params)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert field in response.json()

    def test_invalid_hidden_filter_message(self):
        response = _auth_client(_user(RoleCode.STAFF)).get(QUEUE_URL, {"hidden": "quizas"})

        assert response.json()["hidden"] == [INVALID_HIDDEN_FILTER_ERROR]

    def test_schema_documents_endpoint(self):
        paths = APIClient().get("/api/schema/", HTTP_ACCEPT="application/json").json()["paths"]

        assert paths["/api/alerts/moderation/"]["get"]["tags"] == ["Alertas"]
