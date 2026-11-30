"""Tests de las notificaciones al autor de una alerta (BK-09d), de punta a punta por la API."""

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.alerts.models import Alert
from apps.alerts.services import DEFAULT_HIDDEN_REASON
from apps.alerts.tests.factories import AlertFactory
from apps.notifications.models import Notification
from apps.users.models import RoleCode
from apps.users.tests.factories import RoleFactory, UserFactory

pytestmark = pytest.mark.django_db


def _auth_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _staff():
    return UserFactory(role=RoleFactory(code=RoleCode.STAFF))


def _hide(alert: Alert, reason: str = ""):
    return _auth_client(_staff()).post(
        reverse("alerts:alert-hide", args=[alert.id]), {"reason": reason}, format="json"
    )


def _resolve(alert: Alert, actor):
    return _auth_client(actor).post(reverse("alerts:alert-resolve", args=[alert.id]))


class TestHiddenAlertNotification:
    def test_author_is_notified_with_the_reason(self):
        alert = AlertFactory(title="Perro perdido en Plaza Roca")

        assert _hide(alert, "La foto no muestra al animal.").status_code == status.HTTP_200_OK

        notification = Notification.objects.get(recipient=alert.published_by)
        assert notification.title == "Ocultamos tu alerta «Perro perdido en Plaza Roca»"
        assert notification.text == (
            "Motivo: La foto no muestra al animal. Ya no se ve en el listado ni en el mapa."
        )
        assert notification.tag == Notification.Tag.POST
        assert notification.link == "/mis-alertas"

    def test_generic_reason_when_staff_leaves_it_empty(self):
        alert = AlertFactory()

        _hide(alert)

        notification = Notification.objects.get(recipient=alert.published_by)
        assert DEFAULT_HIDDEN_REASON.rstrip(".") in notification.text

    def test_respects_the_author_preference(self):
        alert = AlertFactory()
        alert.published_by.preferences.notify_requests_and_posts = False
        alert.published_by.preferences.save()

        _hide(alert)

        assert not Notification.objects.filter(recipient=alert.published_by).exists()

    def test_no_notification_when_hiding_fails(self):
        alert = AlertFactory()
        _hide(alert)

        assert _hide(alert).status_code == status.HTTP_400_BAD_REQUEST

        assert Notification.objects.filter(recipient=alert.published_by).count() == 1


class TestResolvedAlertNotification:
    @pytest.mark.parametrize("role_code", [RoleCode.STAFF, RoleCode.ADMIN])
    def test_author_is_notified_when_staff_or_admin_resolves(self, role_code):
        alert = AlertFactory(title="Gatito en Banda Norte")

        response = _resolve(alert, UserFactory(role=RoleFactory(code=role_code)))

        assert response.status_code == status.HTTP_200_OK
        notification = Notification.objects.get(recipient=alert.published_by)
        assert notification.title == "Tu alerta «Gatito en Banda Norte» se marcó como resuelta"
        assert notification.tag == Notification.Tag.POST
        assert notification.link == f"/alertas/{alert.id}"

    def test_no_notification_when_the_author_resolves_it(self):
        alert = AlertFactory()

        _resolve(alert, alert.published_by)

        assert not Notification.objects.exists()

    def test_no_notification_for_an_inactive_author(self):
        alert = AlertFactory(published_by=UserFactory(is_active=False))

        response = _resolve(alert, _staff())

        assert response.status_code == status.HTTP_200_OK
        assert not Notification.objects.exists()

    def test_nobody_else_is_notified(self):
        alert = AlertFactory()
        UserFactory.create_batch(3)

        _resolve(alert, _staff())

        assert list(Notification.objects.values_list("recipient_id", flat=True)) == [
            alert.published_by_id
        ]
