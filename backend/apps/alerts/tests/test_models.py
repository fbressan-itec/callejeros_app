"""Tests del modelo `Alert` (DB-01)."""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from apps.alerts.models import Alert
from apps.alerts.tests.factories import AlertFactory

pytestmark = pytest.mark.django_db


class TestAlertModel:
    def test_defaults_and_str(self):
        alert = AlertFactory(title="Perro perdido en Plaza Roca")

        assert alert.status == Alert.Status.OPEN
        assert alert.is_active is True
        assert alert.is_hidden is False
        assert alert.resolved_by is None
        assert alert.hidden_by is None
        assert str(alert) == "Perro perdido en Plaza Roca (Perdido - Abierta)"

    def test_choices_match_db01(self):
        assert set(Alert.Situation.values) == {"lost", "sighted", "emergency"}
        assert set(Alert.Species.values) == {"dog", "cat", "other"}
        assert set(Alert.Status.values) == {"open", "resolved"}

    def test_sighted_is_shown_as_avistado(self):
        assert Alert.Situation.SIGHTED.label == "Avistado"

    def test_coordinates_keep_three_decimals(self):
        for name in ("latitude", "longitude"):
            assert Alert._meta.get_field(name).decimal_places == 3

    @pytest.mark.parametrize(
        ("field", "value"),
        [("latitude", Decimal("-90.001")), ("longitude", Decimal("180.001"))],
    )
    def test_coordinates_out_of_range_are_invalid(self, field, value):
        alert = AlertFactory.build(**{field: value})

        with pytest.raises(ValidationError) as exc:
            alert.full_clean(exclude=["published_by", "photo"])

        assert field in exc.value.message_dict

    def test_most_recent_first_by_default(self):
        older = AlertFactory()
        newer = AlertFactory()

        assert list(Alert.objects.all()) == [newer, older]

    def test_list_index_defined(self):
        index_fields = [tuple(idx.fields) for idx in Alert._meta.indexes]
        assert ("status", "situation", "created_at") in index_fields

    def test_soft_delete_hides_from_active_queryset(self):
        alert = AlertFactory()

        alert.deactivate()

        assert not Alert.objects.active().filter(pk=alert.pk).exists()
        assert Alert.objects.filter(pk=alert.pk).exists()
