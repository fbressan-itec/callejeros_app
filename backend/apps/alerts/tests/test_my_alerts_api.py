"""Tests de "Mis alertas" (`GET /api/alerts/mine/`, BK-09b)."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.alerts.models import Alert
from apps.alerts.services import INVALID_STATUS_FILTER_ERROR
from apps.alerts.tests.factories import AlertFactory
from apps.users.models import RoleCode
from apps.users.tests.factories import RoleFactory, UserFactory

pytestmark = pytest.mark.django_db

MINE_URL = reverse("alerts:alert-mine")


def _auth_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _ids(response) -> list[int]:
    return [item["id"] for item in response.json()["results"]]


class TestMyAlerts:
    def test_requires_an_account(self):
        assert APIClient().get(MINE_URL).status_code == status.HTTP_401_UNAUTHORIZED

    def test_lists_only_own_alerts_most_recent_first(self):
        author = UserFactory()
        older = AlertFactory(published_by=author)
        newer = AlertFactory(published_by=author)
        Alert.objects.filter(pk=older.pk).update(created_at=timezone.now() - timedelta(days=1))
        AlertFactory()

        response = _auth_client(author).get(MINE_URL)

        assert response.status_code == status.HTTP_200_OK
        assert _ids(response) == [newer.id, older.id]

    def test_includes_resolved_and_hidden_but_not_deleted(self):
        author = UserFactory()
        open_alert = AlertFactory(published_by=author)
        resolved = AlertFactory(
            published_by=author,
            status=Alert.Status.RESOLVED,
            resolved_by=author,
            resolved_at=timezone.now(),
        )
        hidden = AlertFactory(
            published_by=author,
            is_hidden=True,
            hidden_by=UserFactory(role=RoleFactory(code=RoleCode.STAFF)),
            hidden_reason="La foto no muestra al animal.",
            hidden_at=timezone.now(),
        )
        deleted = AlertFactory(published_by=author)
        deleted.deactivate()

        response = _auth_client(author).get(MINE_URL)

        assert set(_ids(response)) == {open_alert.id, resolved.id, hidden.id}

    def test_hidden_alert_shows_reason_but_not_who_hid_it(self):
        author = UserFactory()
        AlertFactory(
            published_by=author,
            is_hidden=True,
            hidden_by=UserFactory(role=RoleFactory(code=RoleCode.STAFF)),
            hidden_reason="La foto no muestra al animal.",
            hidden_at=timezone.now(),
        )

        item = _auth_client(author).get(MINE_URL).json()["results"][0]

        assert item["is_hidden"] is True
        assert item["hidden_reason"] == "La foto no muestra al animal."
        assert "hidden_by" not in item

    def test_author_always_sees_own_phone(self):
        author = UserFactory()
        author.preferences.show_phone_in_alerts = False
        author.preferences.save()
        AlertFactory(published_by=author, contact_phone="358 4000000")

        item = _auth_client(author).get(MINE_URL).json()["results"][0]

        assert item["contact_phone"] == "358 4000000"

    def test_filters_by_status(self):
        author = UserFactory()
        AlertFactory(published_by=author)
        resolved = AlertFactory(
            published_by=author,
            status=Alert.Status.RESOLVED,
            resolved_by=author,
            resolved_at=timezone.now(),
        )

        response = _auth_client(author).get(MINE_URL, {"status": "resolved"})

        assert _ids(response) == [resolved.id]

    def test_invalid_status_filter_returns_400(self):
        response = _auth_client(UserFactory()).get(MINE_URL, {"status": "closed"})

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["status"] == [INVALID_STATUS_FILTER_ERROR]

    def test_schema_documents_endpoint(self):
        paths = APIClient().get("/api/schema/", HTTP_ACCEPT="application/json").json()["paths"]

        assert paths["/api/alerts/mine/"]["get"]["tags"] == ["Alertas"]
