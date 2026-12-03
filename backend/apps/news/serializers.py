"""Serializers de la API de noticias (BK-13).

Los serializers solo validan el formato; las reglas de negocio están en `services.py`.
"""

from rest_framework import serializers

from apps.news.models import News
from apps.news.services import (
    BODY_REQUIRED_ERROR,
    PHOTO_REQUIRED_ERROR,
    SUMMARY_REQUIRED_ERROR,
    TAG_COLOR_INVALID_ERROR,
    TAG_LABEL_REQUIRED_ERROR,
    TITLE_REQUIRED_ERROR,
)
from apps.users.models import User
from apps.users.serializers import RoleSummarySerializer

NEWS_TAG_COLOR_CHOICES = News.TagColor.choices


def _required_text(error: str, **kwargs) -> serializers.CharField:
    return serializers.CharField(error_messages={"required": error, "blank": error}, **kwargs)


class NewsAuthorSerializer(serializers.ModelSerializer):
    """Datos públicos de quien publicó la noticia, con su insignia de rol."""

    role = RoleSummarySerializer(read_only=True)

    class Meta:
        model = User
        fields = ("id", "first_name", "last_name", "role")
        read_only_fields = fields


class NewsSerializer(serializers.ModelSerializer):
    """Noticia completa. En `body`, una línea vacía separa los párrafos."""

    author = NewsAuthorSerializer(read_only=True)

    class Meta:
        model = News
        fields = (
            "id",
            "title",
            "summary",
            "body",
            "tag_label",
            "tag_color",
            "place",
            "photo",
            "author",
            "created_at",
        )
        read_only_fields = fields


class NewsCreateSerializer(serializers.Serializer):
    """Valida el formato de entrada para publicar una noticia (multipart con la foto)."""

    title = _required_text(TITLE_REQUIRED_ERROR)
    summary = _required_text(SUMMARY_REQUIRED_ERROR)
    body = _required_text(
        BODY_REQUIRED_ERROR,
        help_text="Texto simple: una línea vacía separa los párrafos.",
    )
    tag_label = _required_text(
        TAG_LABEL_REQUIRED_ERROR,
        help_text='Por ejemplo, "Campaña Barrial".',
    )
    tag_color = serializers.ChoiceField(
        choices=NEWS_TAG_COLOR_CHOICES,
        error_messages={
            "required": TAG_COLOR_INVALID_ERROR,
            "invalid_choice": TAG_COLOR_INVALID_ERROR,
        },
    )
    place = serializers.CharField(required=False, allow_blank=True)
    # `FileField` y no `ImageField`: el formato y el peso los valida el servicio con
    # `validate_image_file`, así los mensajes son los mismos en toda la API.
    photo = serializers.FileField(
        help_text="Foto de la noticia: JPG, PNG o WEBP de hasta 5 MB.",
        error_messages={"required": PHOTO_REQUIRED_ERROR, "empty": PHOTO_REQUIRED_ERROR},
    )


class NewsUpdateSerializer(NewsCreateSerializer):
    """Mismos campos y mensajes que al publicar, pero todos opcionales (edición parcial)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.required = False


class PaginatedNewsSerializer(serializers.Serializer):
    """Respuesta paginada del listado de noticias (12 resultados por página)."""

    count = serializers.IntegerField(read_only=True)
    next = serializers.URLField(allow_null=True, read_only=True)
    previous = serializers.URLField(allow_null=True, read_only=True)
    results = NewsSerializer(many=True, read_only=True)
