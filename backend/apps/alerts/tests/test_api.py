"""Tests de integración de la API de alertas (BK-09a)."""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.alerts.models import Alert
from apps.alerts.services import PHOTO_REQUIRED_ERROR
from apps.core.validators import IMAGE_TOO_LARGE_ERROR
from apps.pets.tests.factories import make_test_image_file
from apps.users.tests.factories import UserFactory

pytestmark = pytest.mark.django_db

CREATE_URL = reverse("alerts:alert-list-create")


def _auth_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _payload(**overrides) -> dict:
    data = {
        "title": "Gatito atigrado avistado en Banda Norte",
        "situation": Alert.Situation.SIGHTED,
        "species": Alert.Species.CAT,
        "location_text": "Marcelo T. de Alvear al 1400",
        "latitude": "-33.10987654",
        "longitude": "-64.34012345",
        "description": "Gatito manso y limpio.",
        "contact_phone": "358 4987654",
        "photo": make_test_image_file("gatito.jpg"),
    }
    data.update(overrides)
    return data


class TestCreateAlertApi:
    def test_member_publishes_alert_instantly(self):
        author = UserFactory()

        response = _auth_client(author).post(CREATE_URL, _payload(), format="multipart")

        assert response.status_code == status.HTTP_201_CREATED
        body = response.json()
        assert body["status"] == "open"
        assert body["situation"] == "sighted"
        assert body["latitude"] == -33.110
        assert body["longitude"] == -64.340
        assert body["contact_phone"] == "358 4987654"
        assert body["published_by"]["id"] == author.id
        assert body["published_by"]["role"]["code"] == "member"
        assert body["photo"].endswith(".jpg")
        assert "hidden_reason" not in body
        assert Alert.objects.filter(pk=body["id"], published_by=author).exists()

    def test_visitor_without_account_gets_401(self):
        response = APIClient().post(CREATE_URL, _payload(), format="multipart")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert not Alert.objects.exists()

    def test_missing_photo_returns_400_with_message(self):
        payload = _payload()
        payload.pop("photo")

        response = _auth_client(UserFactory()).post(CREATE_URL, payload, format="multipart")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["photo"] == [PHOTO_REQUIRED_ERROR]

    def test_missing_coordinates_returns_400(self):
        payload = _payload()
        payload.pop("latitude")

        response = _auth_client(UserFactory()).post(CREATE_URL, payload, format="multipart")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "latitude" in response.json()

    def test_photo_over_5_mb_is_rejected(self):
        big = SimpleUploadedFile("grande.jpg", b"0" * (5 * 1024 * 1024 + 1))

        response = _auth_client(UserFactory()).post(
            CREATE_URL, _payload(photo=big), format="multipart"
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["photo"] == [IMAGE_TOO_LARGE_ERROR]
        assert not Alert.objects.exists()

    def test_schema_documents_create_endpoint(self):
        schema = APIClient().get("/api/schema/", HTTP_ACCEPT="application/json").json()

        operation = schema["paths"]["/api/alerts/"]["post"]
        assert operation["tags"] == ["Alertas"]
        assert "201" in operation["responses"]
