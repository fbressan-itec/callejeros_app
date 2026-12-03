"""Tests de los avisos de una noticia nueva, de punta a punta por la API (BK-13c)."""

import pytest
from django.core.management import call_command
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.news.models import News
from apps.news.services import create_news
from apps.news.tests.factories import NewsFactory, make_user
from apps.notifications.models import Notification
from apps.pets.tests.factories import make_test_image_file
from apps.users.models import RoleCode, UserPreferences

pytestmark = pytest.mark.django_db

LIST_URL = reverse("news:news-list-create")


def _client(user) -> APIClient:
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return client


def _data() -> dict:
    return {
        "title": "Feria de adopción",
        "summary": "Vení a conocer a los rescatados.",
        "body": "Te esperamos.",
        "tag_label": "Campaña Barrial",
        "tag_color": "blue",
    }


def _publish(user, **overrides):
    payload = {**_data(), "photo": make_test_image_file("n.jpg"), **overrides}
    return _client(user).post(LIST_URL, payload, format="multipart")


def _set_preference(user, enabled: bool) -> None:
    UserPreferences.objects.update_or_create(
        user=user, defaults={"notify_news_and_events": enabled}
    )


def test_notifies_active_users_but_not_the_author():
    author = make_user(RoleCode.STAFF)
    member = make_user(RoleCode.MEMBER)
    shelter = make_user(RoleCode.VERIFIED_SHELTER)

    response = _publish(author)

    assert response.status_code == 201
    recipients = Notification.objects.values_list("recipient_id", flat=True)
    assert sorted(recipients) == sorted([member.pk, shelter.pk])
    body = _client(member).get("/api/notifications/").json()
    assert body["count"] == 1
    item = body["results"][0]
    assert item["title"] == "Nueva noticia: Feria de adopción"
    assert item["text"] == "Vení a conocer a los rescatados."
    assert item["tag"] == Notification.Tag.COMMUNITY
    assert item["link"] == f"/noticias/{response.json()['id']}"
    assert item["is_read"] is False


def test_respects_the_preference():
    enabled, disabled, without = (make_user(RoleCode.MEMBER) for _ in range(3))
    _set_preference(enabled, True)
    _set_preference(disabled, False)
    UserPreferences.objects.filter(user=without).delete()

    _publish(make_user(RoleCode.STAFF))

    recipients = Notification.objects.values_list("recipient_id", flat=True)
    assert sorted(recipients) == sorted([enabled.pk, without.pk])


def test_does_not_notify_inactive_users():
    make_user(RoleCode.MEMBER, is_active=False)

    _publish(make_user(RoleCode.STAFF))

    assert not Notification.objects.exists()


def test_failed_publication_does_not_notify():
    make_user(RoleCode.MEMBER)

    assert _publish(make_user(RoleCode.STAFF), title="").status_code == 400
    assert not Notification.objects.exists()


def test_news_is_not_created_if_the_notification_fails(monkeypatch):
    def fail(**kwargs):
        raise RuntimeError

    monkeypatch.setattr("apps.news.services.notify_news_published", fail)

    with pytest.raises(RuntimeError):
        create_news(
            actor=make_user(RoleCode.STAFF), data=_data(), photo=make_test_image_file("n.jpg")
        )
    assert not News.objects.exists()


def test_editing_and_deleting_do_not_notify():
    make_user(RoleCode.MEMBER)
    news = NewsFactory()
    client = _client(news.author)
    url = reverse("news:news-detail", args=[news.pk])

    assert client.patch(url, {"title": "Nuevo"}, format="json").status_code == 200
    assert client.delete(url).status_code == 204

    assert not Notification.objects.exists()


def test_seed_does_not_notify(settings):
    settings.DEBUG = True
    settings.SEED_USER_PASSWORD = "clave-seed-test-123"

    call_command("seed")

    assert News.objects.exists()
    assert not Notification.objects.filter(title__startswith="Nueva noticia:").exists()


def test_number_of_queries_does_not_depend_on_users(django_assert_max_num_queries):
    author = make_user(RoleCode.STAFF)
    for _ in range(30):
        make_user(RoleCode.MEMBER)

    with django_assert_max_num_queries(8):
        create_news(actor=author, data=_data(), photo=make_test_image_file("n.jpg"))

    assert Notification.objects.count() == 30
