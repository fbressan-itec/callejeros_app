"""Tests del seed idempotente de noticias (`apps/news/seed.py`)."""

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.news import seed as news_seed
from apps.news.models import News
from apps.news.services import get_public_news_queryset

pytestmark = pytest.mark.django_db

MOCKUP_TITLES = [
    "Gran Feria de Adopción en Plaza Olmos",
    "Jornada de Castración Gratuita en Alberdi",
]


@pytest.fixture(autouse=True)
def seed_settings(settings):
    """El comando `seed` solo corre en desarrollo y necesita la clave de los usuarios."""
    settings.DEBUG = True
    settings.SEED_USER_PASSWORD = "clave-seed-test-123"


def test_creates_mockup_news_in_order_with_valid_data():
    call_command("seed")

    assert list(get_public_news_queryset().values_list("title", flat=True)) == MOCKUP_TITLES
    for news in News.objects.all():
        news.full_clean()
        assert len(news.body.split("\n\n")) == 4
        assert news.photo.name.startswith("news/photos/seed-")
        assert news.photo.size > 10_000


def test_can_run_twice_without_duplicating_and_respects_deactivation():
    call_command("seed")
    news = News.objects.get(title=MOCKUP_TITLES[0])
    photo_name = news.photo.name
    news.summary = "Cambiado"
    news.save()
    news.deactivate()

    call_command("seed")

    news.refresh_from_db()
    assert News.objects.count() == 2
    assert news.is_active is False
    assert news.photo.name == photo_name
    assert news.summary == news_seed.SEED_NEWS[0]["summary"]


def test_raises_clear_error_without_users():
    with pytest.raises(CommandError, match="No se encontró el usuario de prueba"):
        news_seed.run()
