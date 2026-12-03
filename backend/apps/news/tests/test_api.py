"""Tests de la API de noticias: publicar, listar y ver (BK-13a)."""

from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.validators import IMAGE_TOO_LARGE_ERROR, INVALID_IMAGE_FORMAT_ERROR
from apps.news.models import News
from apps.news.services import (
    MAX_PLACE_LENGTH,
    MAX_TITLE_LENGTH,
    PHOTO_REQUIRED_ERROR,
    PLACE_TOO_LONG_ERROR,
    TAG_COLOR_INVALID_ERROR,
    TITLE_REQUIRED_ERROR,
    TITLE_TOO_LONG_ERROR,
)
from apps.news.tests.factories import NewsFactory, make_user
from apps.pets.tests.factories import make_test_image_file
from apps.users.models import RoleCode
from apps.users.tests.factories import RoleFactory

pytestmark = pytest.mark.django_db

LIST_URL = reverse("news:news-list-create")


def _detail_url(news: News) -> str:
    return reverse("news:news-detail", args=[news.pk])


def _auth_client(user) -> APIClient:
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return client


def _payload(**overrides) -> dict:
    return {
        "title": "Feria de adopción",
        "summary": "Vení a conocer a los rescatados.",
        "body": "Primer párrafo.\r\n\r\nSegundo párrafo.",
        "tag_label": "Próximo Sábado • 16:00 hs",
        "tag_color": "emerald",
        "place": "Plaza Olmos",
        "photo": make_test_image_file("noticia.jpg"),
        **overrides,
    }


def _post(user, **overrides):
    payload = {k: v for k, v in _payload(**overrides).items() if v is not None}
    return _auth_client(user).post(LIST_URL, payload, format="multipart")


class TestCreateNews:
    @pytest.mark.parametrize("role", [RoleCode.VERIFIED_SHELTER, RoleCode.STAFF, RoleCode.ADMIN])
    def test_allowed_roles_publish_instantly(self, role):
        author = make_user(role)

        response = _post(author)

        assert response.status_code == 201
        body = response.json()
        assert body["author"]["id"] == author.pk
        assert body["author"]["role"]["code"] == role
        assert set(body["author"]) == {"id", "first_name", "last_name", "role"}
        assert body["body"] == "Primer párrafo.\n\nSegundo párrafo."
        assert APIClient().get(LIST_URL).json()["count"] == 1

    def test_member_gets_403(self):
        assert _post(make_user(RoleCode.MEMBER)).status_code == 403
        assert not News.objects.exists()

    def test_visitor_gets_401(self):
        response = APIClient().post(LIST_URL, _payload(), format="multipart")

        assert response.status_code == 401
        assert not News.objects.exists()

    @pytest.mark.parametrize("place", [None, ""])
    def test_place_is_optional(self, place):
        response = _post(make_user(RoleCode.STAFF), place=place)

        assert response.status_code == 201
        assert response.json()["place"] == ""

    @pytest.mark.parametrize("field", ["title", "summary", "body", "tag_label"])
    @pytest.mark.parametrize("value", [None, "", "   "])
    def test_required_texts(self, field, value):
        response = _post(make_user(RoleCode.STAFF), **{field: value})

        assert response.status_code == 400
        assert field in response.json()

    @pytest.mark.parametrize(
        ("overrides", "expected"),
        [
            ({"title": None}, {"title": [TITLE_REQUIRED_ERROR]}),
            ({"title": "a" * (MAX_TITLE_LENGTH + 1)}, {"title": [TITLE_TOO_LONG_ERROR]}),
            ({"place": "a" * (MAX_PLACE_LENGTH + 1)}, {"place": [PLACE_TOO_LONG_ERROR]}),
            ({"tag_color": "red"}, {"tag_color": [TAG_COLOR_INVALID_ERROR]}),
            ({"tag_color": None}, {"tag_color": [TAG_COLOR_INVALID_ERROR]}),
            ({"photo": None}, {"photo": [PHOTO_REQUIRED_ERROR]}),
        ],
    )
    def test_error_messages(self, overrides, expected):
        response = _post(make_user(RoleCode.STAFF), **overrides)

        assert response.status_code == 400
        assert response.json() == expected

    def test_text_at_the_limit_is_accepted(self):
        assert _post(make_user(RoleCode.STAFF), title="a" * MAX_TITLE_LENGTH).status_code == 201

    def test_fake_image_is_rejected(self):
        fake = SimpleUploadedFile("foto.jpg", b"no soy una imagen", content_type="image/jpeg")

        response = _post(make_user(RoleCode.STAFF), photo=fake)

        assert response.status_code == 400
        assert response.json()["photo"] == [INVALID_IMAGE_FORMAT_ERROR]

    def test_photo_over_5_mb_is_rejected(self):
        big = SimpleUploadedFile("g.jpg", b"0" * (5 * 1024 * 1024 + 1), content_type="image/jpeg")

        response = _post(make_user(RoleCode.STAFF), photo=big)

        assert response.status_code == 400
        assert response.json()["photo"] == [IMAGE_TOO_LARGE_ERROR]


class TestListNews:
    def test_public_and_newest_first(self):
        old = NewsFactory()
        new = NewsFactory()
        News.objects.filter(pk=old.pk).update(created_at=timezone.now() + timedelta(days=1))

        response = APIClient().get(LIST_URL)

        assert response.status_code == 200
        assert [item["id"] for item in response.json()["results"]] == [old.pk, new.pk]

    def test_pages_of_twelve(self):
        NewsFactory.create_batch(13, author=make_user(RoleCode.STAFF))

        body = APIClient().get(LIST_URL).json()

        assert body["count"] == 13
        assert len(body["results"]) == 12
        assert len(APIClient().get(LIST_URL, {"page": 2}).json()["results"]) == 1

    def test_does_not_query_per_item(self, django_assert_num_queries):
        NewsFactory.create_batch(3)

        with django_assert_num_queries(2):
            APIClient().get(LIST_URL)


class TestVisibility:
    def test_detail_is_public(self):
        news = NewsFactory()

        response = APIClient().get(_detail_url(news))

        assert response.status_code == 200
        assert response.json()["body"] == news.body

    def test_deactivated_news_is_not_shown(self):
        news = NewsFactory()
        news.deactivate()

        assert APIClient().get(LIST_URL).json()["count"] == 0
        assert APIClient().get(_detail_url(news)).status_code == 404

    def test_inactive_author_hides_news_for_everyone_until_reactivated(self):
        news = NewsFactory()
        author = news.author
        author.is_active = False
        author.save()

        assert APIClient().get(LIST_URL).json()["count"] == 0
        assert APIClient().get(_detail_url(news)).status_code == 404
        admin_client = _auth_client(make_user(RoleCode.ADMIN))
        assert admin_client.get(_detail_url(news)).status_code == 404
        news.refresh_from_db()
        assert news.is_active is True

        author.is_active = True
        author.save()
        assert APIClient().get(_detail_url(news)).status_code == 200

    def test_news_stays_visible_if_author_loses_the_role(self):
        author = make_user(RoleCode.VERIFIED_SHELTER)
        news = NewsFactory(author=author)
        author.role = RoleFactory(code=RoleCode.MEMBER)
        author.save()

        assert APIClient().get(_detail_url(news)).status_code == 200

    def test_unknown_id_returns_404(self):
        assert APIClient().get(reverse("news:news-detail", args=[999])).status_code == 404
