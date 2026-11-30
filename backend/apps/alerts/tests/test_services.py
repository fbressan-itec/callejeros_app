"""Tests de las reglas de negocio de publicación de alertas (BK-09a)."""

from decimal import Decimal

import pytest
from django.contrib.auth.models import AnonymousUser
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.alerts.models import Alert
from apps.alerts.services import (
    COORDINATES_REQUIRED_ERROR,
    LATITUDE_INVALID_ERROR,
    LONGITUDE_INVALID_ERROR,
    PHOTO_REQUIRED_ERROR,
    TITLE_TOO_LONG_ERROR,
    can_see_contact_phone,
    create_alert,
    round_coordinate,
)
from apps.alerts.tests.factories import AlertFactory
from apps.pets.tests.factories import make_test_image_file
from apps.users.models import RoleCode
from apps.users.tests.factories import RoleFactory, UserFactory

pytestmark = pytest.mark.django_db


def _valid_data(**overrides) -> dict:
    data = {
        "title": "Perro mestizo extraviado en Plaza Roca",
        "situation": Alert.Situation.LOST,
        "species": Alert.Species.DOG,
        "location_text": "Plaza Roca (Centro)",
        "latitude": -33.12345678,
        "longitude": -64.34956789,
        "description": "Mestizo mediano color canela con collar azul.",
        "contact_phone": "358 4123456",
    }
    data.update(overrides)
    return data


class TestRoundCoordinate:
    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            (-33.12345678, Decimal("-33.123")),
            (-64.3495, Decimal("-64.350")),
            ("-33.1", Decimal("-33.100")),
            (0.1 + 0.2, Decimal("0.300")),
        ],
    )
    def test_rounds_to_block_level(self, value, expected):
        assert round_coordinate(value) == expected


class TestCreateAlert:
    def test_publishes_open_alert_with_rounded_coordinates(self):
        author = UserFactory()

        alert = create_alert(
            actor=author,
            data=_valid_data(title="  Perro en Plaza Roca  "),
            photo=make_test_image_file("alerta.jpg"),
        )

        alert.refresh_from_db()
        assert alert.status == Alert.Status.OPEN
        assert alert.published_by == author
        assert alert.title == "Perro en Plaza Roca"
        assert alert.latitude == Decimal("-33.123")
        assert alert.longitude == Decimal("-64.350")
        assert alert.is_hidden is False
        assert alert.photo.name.startswith("alerts/photos/")

    @pytest.mark.parametrize("actor", [None, AnonymousUser()])
    def test_requires_an_account(self, actor):
        with pytest.raises(PermissionDenied):
            create_alert(actor=actor, data=_valid_data(), photo=make_test_image_file())

    def test_inactive_user_cannot_publish(self):
        with pytest.raises(PermissionDenied):
            create_alert(
                actor=UserFactory(is_active=False),
                data=_valid_data(),
                photo=make_test_image_file(),
            )

    def test_photo_is_required(self):
        with pytest.raises(ValidationError) as exc:
            create_alert(actor=UserFactory(), data=_valid_data(), photo=None)

        assert exc.value.detail["photo"] == [PHOTO_REQUIRED_ERROR]

    def test_photo_must_be_a_real_image(self):
        fake = make_test_image_file("alerta.gif", img_format="GIF")

        with pytest.raises(ValidationError) as exc:
            create_alert(actor=UserFactory(), data=_valid_data(), photo=fake)

        assert "photo" in exc.value.detail

    @pytest.mark.parametrize(
        ("field", "value", "error"),
        [
            ("latitude", None, COORDINATES_REQUIRED_ERROR),
            ("latitude", -90.5, LATITUDE_INVALID_ERROR),
            ("longitude", 181, LONGITUDE_INVALID_ERROR),
            ("longitude", "no es un número", LONGITUDE_INVALID_ERROR),
            ("longitude", float("nan"), LONGITUDE_INVALID_ERROR),
        ],
    )
    def test_coordinates_are_required_and_in_range(self, field, value, error):
        with pytest.raises(ValidationError) as exc:
            create_alert(
                actor=UserFactory(),
                data=_valid_data(**{field: value}),
                photo=make_test_image_file(),
            )

        assert exc.value.detail[field] == [error]

    @pytest.mark.parametrize("field", ["title", "location_text", "description", "contact_phone"])
    def test_text_fields_are_required(self, field):
        with pytest.raises(ValidationError) as exc:
            create_alert(
                actor=UserFactory(),
                data=_valid_data(**{field: "   "}),
                photo=make_test_image_file(),
            )

        assert field in exc.value.detail

    def test_title_max_length(self):
        with pytest.raises(ValidationError) as exc:
            create_alert(
                actor=UserFactory(),
                data=_valid_data(title="x" * 101),
                photo=make_test_image_file(),
            )

        assert exc.value.detail["title"] == [TITLE_TOO_LONG_ERROR]

    def test_only_the_three_situations_are_valid(self):
        with pytest.raises(ValidationError) as exc:
            create_alert(
                actor=UserFactory(),
                data=_valid_data(situation="urgent"),
                photo=make_test_image_file(),
            )

        assert "situation" in exc.value.detail


class TestCanSeeContactPhone:
    def _alert_with_hidden_phone(self) -> Alert:
        alert = AlertFactory()
        alert.published_by.preferences.show_phone_in_alerts = False
        alert.published_by.preferences.save()
        return alert

    def test_phone_is_public_by_default(self):
        assert can_see_contact_phone(alert=AlertFactory(), viewer=AnonymousUser()) is True

    def test_hidden_for_visitors_and_members_when_author_turned_it_off(self):
        alert = self._alert_with_hidden_phone()

        assert can_see_contact_phone(alert=alert, viewer=AnonymousUser()) is False
        assert can_see_contact_phone(alert=alert, viewer=UserFactory()) is False

    def test_author_and_moderators_always_see_it(self):
        alert = self._alert_with_hidden_phone()
        staff = UserFactory(role=RoleFactory(code=RoleCode.STAFF))

        assert can_see_contact_phone(alert=alert, viewer=alert.published_by) is True
        assert can_see_contact_phone(alert=alert, viewer=staff) is True
