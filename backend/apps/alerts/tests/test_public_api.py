"""Tests del listado, el mapa y la ficha públicos de alertas (BK-09a)."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.alerts.models import Alert
from apps.alerts.services import (
    INVALID_SITUATION_FILTER_ERROR,
    INVALID_STATUS_FILTER_ERROR,
)
from apps.alerts.tests.factories import AlertFactory
from apps.users.models import RoleCode
from apps.users.tests.factories import RoleFactory, UserFactory

pytestmark = pytest.mark.django_db

LIST_URL = reverse("alerts:alert-list-create")
MAP_URL = reverse("alerts:alert-map")


def _detail_url(alert_id: int) -> str:
    return reverse("alerts:alert-detail", args=[alert_id])


def _auth_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _ids(response) -> list[int]:
    body = response.json()
    items = body["results"] if isinstance(body, dict) else body
    return [item["id"] for item in items]


def _hidden_alert(**kwargs) -> Alert:
    return AlertFactory(
        is_hidden=True,
        hidden_by=UserFactory(role=RoleFactory(code=RoleCode.STAFF)),
        hidden_reason="Contenido que no corresponde.",
        hidden_at=timezone.now(),
        **kwargs,
    )


def _set_created_at(alert: Alert, minutes_ago: int) -> None:
    Alert.objects.filter(pk=alert.pk).update(
        created_at=timezone.now() - timedelta(minutes=minutes_ago)
    )


class TestAlertList:
    def test_is_public_paginated_and_most_recent_first(self):
        older = AlertFactory()
        newer = AlertFactory()
        _set_created_at(older, 120)
        _set_created_at(newer, 15)

        response = APIClient().get(LIST_URL)

        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert set(body) == {"count", "next", "previous", "results"}
        assert _ids(response) == [newer.id, older.id]

    def test_paginates_12_per_page(self):
        AlertFactory.create_batch(13)

        body = APIClient().get(LIST_URL).json()

        assert body["count"] == 13
        assert len(body["results"]) == 12
        assert body["next"] is not None

    def test_shows_only_open_by_default_and_resolved_with_filter(self):
        open_alert = AlertFactory()
        resolved = AlertFactory(status=Alert.Status.RESOLVED, resolved_at=timezone.now())

        assert _ids(APIClient().get(LIST_URL)) == [open_alert.id]
        assert _ids(APIClient().get(LIST_URL, {"status": "resolved"})) == [resolved.id]

    def test_filters_by_situation(self):
        AlertFactory(situation=Alert.Situation.LOST)
        emergency = AlertFactory(situation=Alert.Situation.EMERGENCY)

        response = APIClient().get(LIST_URL, {"situation": "emergency"})

        assert _ids(response) == [emergency.id]

    @pytest.mark.parametrize(
        ("params", "field", "error"),
        [
            ({"situation": "encontrado"}, "situation", INVALID_SITUATION_FILTER_ERROR),
            ({"status": "closed"}, "status", INVALID_STATUS_FILTER_ERROR),
        ],
    )
    def test_invalid_filters_return_400(self, params, field, error):
        response = APIClient().get(LIST_URL, params)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()[field] == [error]

    def test_excludes_deleted_hidden_and_inactive_authors(self):
        visible = AlertFactory()
        deleted = AlertFactory()
        deleted.deactivate()
        _hidden_alert()
        AlertFactory(published_by=UserFactory(is_active=False))

        assert _ids(APIClient().get(LIST_URL)) == [visible.id]

    def test_does_not_expose_moderation_data(self):
        AlertFactory()

        item = APIClient().get(LIST_URL).json()["results"][0]

        for field in ("is_hidden", "hidden_by", "hidden_reason", "hidden_at", "is_active"):
            assert field not in item

    def test_phone_is_null_when_author_hides_it(self):
        alert = AlertFactory()
        alert.published_by.preferences.show_phone_in_alerts = False
        alert.published_by.preferences.save()

        item = APIClient().get(LIST_URL).json()["results"][0]

        assert item["contact_phone"] is None


class TestAlertMap:
    def test_returns_only_open_markers_without_pagination(self):
        open_alert = AlertFactory()
        AlertFactory(status=Alert.Status.RESOLVED, resolved_at=timezone.now())
        _hidden_alert()

        response = APIClient().get(MAP_URL)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == [
            {
                "id": open_alert.id,
                "title": open_alert.title,
                "situation": "lost",
                "latitude": -33.123,
                "longitude": -64.349,
            }
        ]


class TestAlertDetail:
    def test_open_and_resolved_alerts_are_public(self):
        open_alert = AlertFactory()
        resolved = AlertFactory(status=Alert.Status.RESOLVED, resolved_at=timezone.now())

        for alert in (open_alert, resolved):
            response = APIClient().get(_detail_url(alert.id))
            assert response.status_code == status.HTTP_200_OK
            assert response.json()["id"] == alert.id

        assert APIClient().get(_detail_url(resolved.id)).json()["status"] == "resolved"

    def test_deleted_alert_is_404_even_for_its_author(self):
        alert = AlertFactory()
        alert.deactivate()

        response = _auth_client(alert.published_by).get(_detail_url(alert.id))

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_hidden_alert_is_404_for_visitors_and_other_members(self):
        alert = _hidden_alert()

        assert APIClient().get(_detail_url(alert.id)).status_code == status.HTTP_404_NOT_FOUND
        assert (
            _auth_client(UserFactory()).get(_detail_url(alert.id)).status_code
            == status.HTTP_404_NOT_FOUND
        )

    @pytest.mark.parametrize("role_code", [RoleCode.STAFF, RoleCode.ADMIN])
    def test_hidden_alert_is_visible_to_author_and_moderators(self, role_code):
        alert = _hidden_alert()
        moderator = UserFactory(role=RoleFactory(code=role_code))

        for viewer in (alert.published_by, moderator):
            response = _auth_client(viewer).get(_detail_url(alert.id))
            assert response.status_code == status.HTTP_200_OK

    def test_alert_of_inactive_author_is_404_for_visitors(self):
        alert = AlertFactory(published_by=UserFactory(is_active=False))

        response = APIClient().get(_detail_url(alert.id))

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_unknown_alert_is_404(self):
        assert APIClient().get(_detail_url(999_999)).status_code == status.HTTP_404_NOT_FOUND


def test_schema_documents_public_endpoints():
    paths = APIClient().get("/api/schema/", HTTP_ACCEPT="application/json").json()["paths"]

    assert paths["/api/alerts/"]["get"]["tags"] == ["Alertas"]
    assert paths["/api/alerts/map/"]["get"]["tags"] == ["Alertas"]
    assert paths["/api/alerts/{alert_id}/"]["get"]["tags"] == ["Alertas"]
