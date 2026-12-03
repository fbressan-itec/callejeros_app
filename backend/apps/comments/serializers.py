"""Serializers de la API de comentarios (BK-10).

Los serializers solo validan el formato; las reglas de negocio están en `services.py`.
"""

from rest_framework import serializers

from apps.comments.models import Comment
from apps.comments.services import (
    MAX_TEXT_LENGTH,
    TEXT_REQUIRED_ERROR,
    get_author_display_name,
    get_author_photo,
)
from apps.users.models import User
from apps.users.serializers import RoleSummarySerializer


class CommentAuthorSerializer(serializers.ModelSerializer):
    """Autor con su nombre corto, su insignia de rol y su foto (si quiere mostrarla)."""

    display_name = serializers.SerializerMethodField(
        help_text='Nombre e inicial del apellido ("Carla M."); un refugio, completo.'
    )
    role = RoleSummarySerializer(read_only=True)
    photo = serializers.SerializerMethodField(
        help_text="`null` si no tiene foto o no la quiere mostrar: va la inicial."
    )

    class Meta:
        model = User
        fields = ("id", "display_name", "role", "photo")
        read_only_fields = fields

    def get_display_name(self, author: User) -> str:
        return get_author_display_name(author)

    def get_photo(self, author: User) -> str | None:
        return get_author_photo(author)


class CommentSerializer(serializers.ModelSerializer):
    """Comentario visible. No expone los datos de moderación."""

    author = CommentAuthorSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ("id", "text", "author", "created_at")
        read_only_fields = fields


class CommentWriteSerializer(serializers.Serializer):
    """Texto de un comentario (texto simple, con saltos de línea)."""

    text = serializers.CharField(
        help_text=f"Hasta {MAX_TEXT_LENGTH} caracteres.",
        error_messages={"required": TEXT_REQUIRED_ERROR, "blank": TEXT_REQUIRED_ERROR},
    )


class PaginatedCommentSerializer(serializers.Serializer):
    """Respuesta paginada de comentarios (12 resultados por página)."""

    count = serializers.IntegerField(read_only=True)
    next = serializers.URLField(allow_null=True, read_only=True)
    previous = serializers.URLField(allow_null=True, read_only=True)
    results = CommentSerializer(many=True, read_only=True)


class CommentModerationUserSerializer(serializers.ModelSerializer):
    """Persona vista por Staff: nombre completo, rol y si su cuenta está activa."""

    role = RoleSummarySerializer(read_only=True)

    class Meta:
        model = User
        fields = ("id", "first_name", "last_name", "role", "is_active")
        read_only_fields = fields


class CommentTargetSerializer(serializers.Serializer):
    """Alerta o noticia del comentario, para mostrar su título y enlazarla."""

    id = serializers.IntegerField(read_only=True)
    title = serializers.CharField(read_only=True)


class CommentModerationSerializer(serializers.ModelSerializer):
    """Comentario visto desde el panel de Staff: suma la moderación y a qué pertenece.

    Solo uno de `alert` y `news` tiene valor; el otro es `null`.
    """

    author = CommentModerationUserSerializer(read_only=True)
    alert = CommentTargetSerializer(read_only=True, allow_null=True)
    news = CommentTargetSerializer(read_only=True, allow_null=True)
    hidden_by = CommentModerationUserSerializer(read_only=True, allow_null=True)

    class Meta:
        model = Comment
        fields = (
            "id",
            "text",
            "author",
            "alert",
            "news",
            "created_at",
            "is_hidden",
            "hidden_by",
            "hidden_reason",
            "hidden_at",
        )
        read_only_fields = fields


class PaginatedCommentModerationSerializer(serializers.Serializer):
    """Respuesta paginada de la lista de moderación (12 resultados por página)."""

    count = serializers.IntegerField(read_only=True)
    next = serializers.URLField(allow_null=True, read_only=True)
    previous = serializers.URLField(allow_null=True, read_only=True)
    results = CommentModerationSerializer(many=True, read_only=True)


class CommentHideSerializer(serializers.Serializer):
    """Motivo opcional para ocultar un comentario (si viene vacío se guarda uno genérico)."""

    reason = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
        help_text="Motivo para el autor (opcional, hasta 255 caracteres).",
    )
