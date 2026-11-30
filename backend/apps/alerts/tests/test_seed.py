"""Tests del seed idempotente de alertas (`apps/alerts/seed.py`)."""

from decimal import Decimal

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from apps.alerts import seed as alerts_seed
from apps.alerts.models import Alert
from apps.alerts.services import get_map_alerts_queryset, get_public_alerts_queryset

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def seed_settings(settings):
    """El comando `seed` solo corre en desarrollo y necesita la clave de los usuarios."""
    settings.DEBUG = True
    settings.SEED_USER_PASSWORD = "clave-seed-test-123"


MOCKUP_TITLES = [
    "Perro mestizo extraviado en Plaza Roca",
    "Gatito atigrado encontrado en Banda Norte",
    "Perrita con herida visible en pata trasera",
    "Cachorro solitario visto en Costanera Sur",
]


class TestAlertsSeed:
    def test_creates_mockup_alerts_open_and_two_resolved(self):
        call_command("seed")

        assert Alert.objects.count() == len(alerts_seed.SEED_ALERTS) == 6
        open_titles = list(get_public_alerts_queryset().values_list("title", flat=True))
        assert open_titles == MOCKUP_TITLES
        assert get_public_alerts_queryset(status=Alert.Status.RESOLVED).count() == 2
        assert get_map_alerts_queryset().count() == 4

    def test_resolved_alerts_keep_who_and_when(self):
        call_command("seed")

        for alert in Alert.objects.filter(status=Alert.Status.RESOLVED):
            assert alert.resolved_by is not None
            assert alert.created_at < alert.resolved_at < timezone.now()

    def test_photos_are_real_seed_images(self):
        call_command("seed")

        for alert in Alert.objects.all():
            assert alert.photo.name.startswith("alerts/photos/seed-")
            assert alert.photo.size > 10_000

    def test_coordinates_are_block_level(self):
        call_command("seed")

        for alert in Alert.objects.all():
            for value in (alert.latitude, alert.longitude):
                assert value == value.quantize(Decimal("0.001"))

    def test_can_run_twice_without_duplicating(self):
        call_command("seed")
        call_command("seed")

        assert Alert.objects.count() == 6

    def test_respects_changes_made_from_the_app(self):
        call_command("seed")
        lost = Alert.objects.get(title=MOCKUP_TITLES[0])
        lost.status = Alert.Status.RESOLVED
        lost.resolved_by = lost.published_by
        lost.resolved_at = timezone.now()
        lost.save()
        deleted = Alert.objects.get(title=MOCKUP_TITLES[1])
        deleted.deactivate()

        call_command("seed")

        lost.refresh_from_db()
        deleted.refresh_from_db()
        assert lost.status == Alert.Status.RESOLVED
        assert deleted.is_active is False
        assert Alert.objects.count() == 6


def test_seed_raises_clear_error_without_users():
    with pytest.raises(CommandError, match="No se encontró el usuario de prueba"):
        alerts_seed.run()
