"""Factories de noticias para tests con factory_boy."""

import factory

from apps.news.models import News
from apps.pets.tests.factories import make_test_image_file
from apps.users.models import RoleCode
from apps.users.tests.factories import RoleFactory, UserFactory


def make_user(role_code: str, **kwargs):
    """Usuario activo con el rol indicado."""
    return UserFactory(role=RoleFactory(code=role_code), **kwargs)


class NewsFactory(factory.django.DjangoModelFactory):
    """Genera una noticia visible publicada por Staff."""

    class Meta:
        model = News

    title = factory.Sequence(lambda n: f"Noticia de prueba {n}")
    summary = "Resumen de la noticia."
    body = "Primer párrafo.\n\nSegundo párrafo."
    tag_label = "Campaña Barrial"
    tag_color = News.TagColor.BLUE
    place = "Plaza Olmos"
    photo = factory.LazyFunction(lambda: make_test_image_file("factory_news.jpg"))
    author = factory.LazyFunction(lambda: make_user(RoleCode.STAFF))
