"""Factories y ayudas de comentarios para tests."""

import factory
from django.utils import timezone
from rest_framework.test import APIClient

from apps.alerts.tests.factories import AlertFactory
from apps.comments.models import Comment
from apps.news.tests.factories import NewsFactory, make_user
from apps.users.models import RoleCode
from apps.users.tests.factories import UserFactory


class CommentFactory(factory.django.DjangoModelFactory):
    """Genera un comentario visible en una alerta abierta."""

    class Meta:
        model = Comment

    text = factory.Sequence(lambda n: f"Comentario de prueba {n}")
    author = factory.SubFactory(UserFactory)
    alert = factory.SubFactory(AlertFactory)


class NewsCommentFactory(CommentFactory):
    """Genera un comentario visible en una noticia."""

    alert = None
    news = factory.SubFactory(NewsFactory)


def make_hidden_comment(**kwargs) -> Comment:
    """Comentario ocultado por Staff."""
    return CommentFactory(
        is_hidden=True,
        hidden_by=make_user(RoleCode.STAFF),
        hidden_reason="No corresponde.",
        hidden_at=timezone.now(),
        **kwargs,
    )


def auth_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client
