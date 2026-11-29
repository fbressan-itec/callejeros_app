"""Factories de alertas para tests con factory_boy."""

from decimal import Decimal

import factory

from apps.alerts.models import Alert
from apps.pets.tests.factories import make_test_image_file
from apps.users.tests.factories import UserFactory


class AlertFactory(factory.django.DjangoModelFactory):
    """Genera una alerta abierta y visible en el centro de Río Cuarto."""

    class Meta:
        model = Alert

    title = factory.Sequence(lambda n: f"Alerta de prueba {n}")
    situation = Alert.Situation.LOST
    species = Alert.Species.DOG
    location_text = "Plaza Roca (Centro)"
    latitude = Decimal("-33.123")
    longitude = Decimal("-64.349")
    description = "Mestizo mediano color canela con collar azul."
    contact_phone = "358 4123456"
    photo = factory.LazyFunction(lambda: make_test_image_file("factory_alert.jpg"))
    published_by = factory.SubFactory(UserFactory)
