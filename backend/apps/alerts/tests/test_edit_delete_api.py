"""Tests de editar y borrar alertas propias (`PATCH`/`DELETE /api/alerts/{id}/`, BK-09b)."""

from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.alerts.models import Alert
from apps.alerts.services import (
    HIDDEN_NOT_EDITABLE_ERROR,
    NOT_AUTHOR_ERROR,
    RESOLVED_NOT_EDITABLE_ERROR,
    TITLE_REQUIRED_ERROR,
)
from apps.alerts.tests.factories import AlertFactory
from apps.pets.tests.factories import make_test_image_file
from apps.users.models import RoleCode
from apps.users.tests.factories import RoleFactory, UserFactory

pytestmark = pytest.mark.django_db


def _url(alert: Alert) -> str:
    return reverse("alerts:alert-detail", args=[alert.id])


def _auth_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _staff():
    return UserFactory(role=RoleFactory(code=RoleCode.STAFF))


def _resolved_alert() -> Alert:
    alert = AlertFactory()
    alert.status = Alert.Status.RESOLVED
    alert.resolved_by = alert.published_by
    alert.resolved_at = timezone.now()
    alert.save()
    return alert


def _hidden_alert() -> Alert:
    return AlertFactory(
        is_hidden=True,
        hidden_by=_staff(),
        hidden_reason="Contenido que no corresponde.",
        hidden_at=timezone.now(),
    )


class TestEditAlert:
    def test_author_edits_only_what_is_sent_and_stays_published(self):
        alert = AlertFactory(title="Perro perdido", situation=Alert.Situation.LOST)

        response = _auth_client(alert.published_by).patch(
            _url(alert),
            {"title": "  Perro perdido en Plaza Roca  ", "latitude": -33.98765},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        alert.refresh_from_db()
        assert alert.title == "Perro perdido en Plaza Roca"
        assert alert.latitude == Decimal("-33.988")
        assert alert.situation == Alert.Situation.LOST
        assert alert.status == Alert.Status.OPEN
        assert alert.is_hidden is False

    def test_author_replaces_the_photo(self):
        alert = AlertFactory()
        old_photo = alert.photo.name

        response = _auth_client(alert.published_by).patch(
            _url(alert),
            {"photo": make_test_image_file("nueva.png", img_format="PNG")},
            format="multipart",
        )

        assert response.status_code == status.HTTP_200_OK
        alert.refresh_from_db()
        assert alert.photo.name != old_photo

    def test_status_cannot_be_changed_by_editing(self):
        alert = AlertFactory()

        _auth_client(alert.published_by).patch(_url(alert), {"status": "resolved"}, format="json")

        alert.refresh_from_db()
        assert alert.status == Alert.Status.OPEN

    def test_invalid_data_returns_400(self):
        alert = AlertFactory()

        response = _auth_client(alert.published_by).patch(
            _url(alert), {"title": "   "}, format="json"
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["title"] == [TITLE_REQUIRED_ERROR]

    def test_resolved_alert_cannot_be_edited(self):
        alert = _resolved_alert()

        response = _auth_client(alert.published_by).patch(
            _url(alert), {"title": "Otro título"}, format="json"
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["detail"] == [RESOLVED_NOT_EDITABLE_ERROR]

    def test_hidden_alert_cannot_be_edited(self):
        alert = _hidden_alert()

        response = _auth_client(alert.published_by).patch(
            _url(alert), {"title": "Otro título"}, format="json"
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["detail"] == [HIDDEN_NOT_EDITABLE_ERROR]

    @pytest.mark.parametrize("make_user", [UserFactory, _staff])
    def test_only_the_author_can_edit(self, make_user):
        alert = AlertFactory(title="Original")

        response = _auth_client(make_user()).patch(
            _url(alert), {"title": "Cambiado"}, format="json"
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert response.json()["detail"] == NOT_AUTHOR_ERROR
        alert.refresh_from_db()
        assert alert.title == "Original"

    def test_visitor_gets_401(self):
        alert = AlertFactory()

        response = APIClient().patch(_url(alert), {"title": "x"}, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestDeleteAlert:
    def test_author_deletes_with_soft_delete(self):
        alert = AlertFactory()

        response = _auth_client(alert.published_by).delete(_url(alert))

        assert response.status_code == status.HTTP_204_NO_CONTENT
        alert.refresh_from_db()
        assert alert.is_active is False
        assert APIClient().get(_url(alert)).status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.parametrize("make_alert", [_resolved_alert, _hidden_alert])
    def test_author_can_delete_resolved_or_hidden(self, make_alert):
        alert = make_alert()

        response = _auth_client(alert.published_by).delete(_url(alert))

        assert response.status_code == status.HTTP_204_NO_CONTENT

    @pytest.mark.parametrize("make_user", [UserFactory, _staff])
    def test_only_the_author_can_delete(self, make_user):
        alert = AlertFactory()

        response = _auth_client(make_user()).delete(_url(alert))

        assert response.status_code == status.HTTP_403_FORBIDDEN
        alert.refresh_from_db()
        assert alert.is_active is True

    def test_deleted_alert_is_404(self):
        alert = AlertFactory()
        alert.deactivate()

        response = _auth_client(alert.published_by).delete(_url(alert))

        assert response.status_code == status.HTTP_404_NOT_FOUND
