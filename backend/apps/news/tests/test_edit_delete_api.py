"""Tests de la API de noticias: editar y dar de baja (BK-13b)."""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import Http404
from django.urls import reverse
from rest_framework.exceptions import PermissionDenied
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.news.models import News
from apps.news.services import (
    MAX_TITLE_LENGTH,
    TAG_COLOR_INVALID_ERROR,
    TITLE_REQUIRED_ERROR,
    TITLE_TOO_LONG_ERROR,
    delete_news,
    update_news,
)
from apps.news.tests.factories import NewsFactory, make_user
from apps.pets.tests.factories import make_test_image_file
from apps.users.models import RoleCode
from apps.users.tests.factories import RoleFactory

pytestmark = pytest.mark.django_db


def _url(news: News) -> str:
    return reverse("news:news-detail", args=[news.pk])


def _client(user) -> APIClient:
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return client


def _edit(user, news, **data):
    return _client(user).patch(_url(news), data, format="json")


def _delete(user, news):
    return _client(user).delete(_url(news))


ALL_PUBLISHERS = [RoleCode.VERIFIED_SHELTER, RoleCode.STAFF, RoleCode.ADMIN]


class TestPermissions:
    @pytest.mark.parametrize("role", ALL_PUBLISHERS)
    def test_author_manages_own_news(self, role):
        author = make_user(role)
        news = NewsFactory(author=author)

        assert _edit(author, news, title="Nuevo").status_code == 200
        assert _delete(author, news).status_code == 204

    @pytest.mark.parametrize("role", [RoleCode.STAFF, RoleCode.ADMIN])
    @pytest.mark.parametrize("author_role", ALL_PUBLISHERS)
    def test_staff_and_admin_manage_all_news(self, role, author_role):
        news = NewsFactory(author=make_user(author_role))
        manager = make_user(role)

        response = _edit(manager, news, title="Nuevo")

        assert response.status_code == 200
        assert response.json()["author"]["id"] == news.author_id
        assert _delete(manager, news).status_code == 204

    @pytest.mark.parametrize("role", [RoleCode.MEMBER, RoleCode.VERIFIED_SHELTER])
    def test_others_get_403(self, role):
        news = NewsFactory()
        other = make_user(role)

        assert _edit(other, news, title="Nuevo").status_code == 403
        assert _delete(other, news).status_code == 403
        news.refresh_from_db()
        assert news.title != "Nuevo"
        assert news.is_active is True

    def test_author_without_the_role_gets_403(self):
        author = make_user(RoleCode.VERIFIED_SHELTER)
        news = NewsFactory(author=author)
        author.role = RoleFactory(code=RoleCode.MEMBER)
        author.save()

        assert _edit(author, news, title="Nuevo").status_code == 403
        assert _delete(author, news).status_code == 403
        with pytest.raises(PermissionDenied):
            update_news(news=news, actor=author, data={"title": "Nuevo"})
        with pytest.raises(PermissionDenied):
            delete_news(news=news, actor=author)

    def test_visitor_gets_401(self):
        news = NewsFactory()

        assert APIClient().patch(_url(news), {"title": "x"}, format="json").status_code == 401
        assert APIClient().delete(_url(news)).status_code == 401


class TestEdit:
    def test_changes_only_what_arrives(self):
        news = NewsFactory()

        response = _edit(news.author, news, title="  Nuevo  ", place="")

        assert response.status_code == 200
        body = response.json()
        assert body["title"] == "Nuevo"
        assert body["place"] == ""
        assert body["body"] == news.body
        assert body["tag_color"] == news.tag_color

    def test_replaces_photo(self):
        news = NewsFactory()
        old_name = news.photo.name

        response = _client(news.author).patch(
            _url(news), {"photo": make_test_image_file("nueva.jpg")}, format="multipart"
        )

        assert response.status_code == 200
        news.refresh_from_db()
        assert news.photo.name != old_name

    def test_author_and_active_cannot_be_changed(self):
        news = NewsFactory()
        author_id = news.author_id

        _edit(news.author, news, author=make_user(RoleCode.ADMIN).pk, is_active=False)

        news.refresh_from_db()
        assert news.author_id == author_id
        assert news.is_active is True

    @pytest.mark.parametrize(
        ("data", "expected"),
        [
            ({"title": "  "}, {"title": [TITLE_REQUIRED_ERROR]}),
            ({"title": "a" * (MAX_TITLE_LENGTH + 1)}, {"title": [TITLE_TOO_LONG_ERROR]}),
            ({"tag_color": "red"}, {"tag_color": [TAG_COLOR_INVALID_ERROR]}),
        ],
    )
    def test_invalid_data(self, data, expected):
        news = NewsFactory()

        response = _edit(news.author, news, **data)

        assert response.status_code == 400
        assert response.json() == expected

    def test_invalid_photo(self):
        news = NewsFactory()
        fake = SimpleUploadedFile("falsa.jpg", b"no soy una imagen", content_type="image/jpeg")

        response = _client(news.author).patch(_url(news), {"photo": fake}, format="multipart")

        assert response.status_code == 400
        assert "photo" in response.json()


class TestDelete:
    def test_is_logical_and_hides_the_news(self):
        news = NewsFactory()

        assert _delete(news.author, news).status_code == 204

        news.refresh_from_db()
        assert news.is_active is False
        assert APIClient().get(_url(news)).status_code == 404

    def test_deactivated_news_cannot_be_managed(self):
        news = NewsFactory()
        stale = News.objects.get(pk=news.pk)
        news.deactivate()

        assert _edit(news.author, news, title="Nuevo").status_code == 404
        assert _delete(news.author, news).status_code == 404
        with pytest.raises(Http404):
            update_news(news=stale, actor=news.author, data={"title": "Nuevo"})

    def test_news_of_inactive_author_cannot_be_managed(self):
        news = NewsFactory()
        news.author.is_active = False
        news.author.save()

        admin = make_user(RoleCode.ADMIN)
        assert _edit(admin, news, title="Nuevo").status_code == 404
        assert _delete(admin, news).status_code == 404
