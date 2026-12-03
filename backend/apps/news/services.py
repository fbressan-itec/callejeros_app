"""Servicios de negocio de noticias y eventos (BK-13)."""

from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.core.validators import validate_image_file
from apps.news.models import News
from apps.notifications.services import notify_news_published
from apps.users.models import User
from apps.users.permissions import (
    FORBIDDEN_ERROR_MESSAGE,
    IsShelterStaffOrAdmin,
    IsStaffOrAdmin,
    user_has_role,
)

# Los mismos roles que deja pasar el permiso de la vista (alcance F1).
PUBLISHER_ROLES = frozenset(IsShelterStaffOrAdmin.allowed_roles)
# Además de las propias, gestionan las noticias de cualquiera.
MANAGER_ROLES = frozenset(IsStaffOrAdmin.allowed_roles)

MAX_TITLE_LENGTH = News._meta.get_field("title").max_length
MAX_SUMMARY_LENGTH = News._meta.get_field("summary").max_length
MAX_BODY_LENGTH = News._meta.get_field("body").max_length
MAX_TAG_LABEL_LENGTH = News._meta.get_field("tag_label").max_length
MAX_PLACE_LENGTH = News._meta.get_field("place").max_length

TITLE_REQUIRED_ERROR = "El título es obligatorio."
TITLE_TOO_LONG_ERROR = f"El título no puede superar los {MAX_TITLE_LENGTH} caracteres."
SUMMARY_REQUIRED_ERROR = "El resumen es obligatorio."
SUMMARY_TOO_LONG_ERROR = f"El resumen no puede superar los {MAX_SUMMARY_LENGTH} caracteres."
BODY_REQUIRED_ERROR = "El texto de la noticia es obligatorio."
BODY_TOO_LONG_ERROR = f"El texto no puede superar los {MAX_BODY_LENGTH} caracteres."
TAG_LABEL_REQUIRED_ERROR = "La etiqueta es obligatoria."
TAG_LABEL_TOO_LONG_ERROR = f"La etiqueta no puede superar los {MAX_TAG_LABEL_LENGTH} caracteres."
TAG_COLOR_INVALID_ERROR = "Elegí un color válido para la etiqueta: verde o azul."
PLACE_TOO_LONG_ERROR = f"El lugar no puede superar los {MAX_PLACE_LENGTH} caracteres."
PHOTO_REQUIRED_ERROR = "Subí una foto para la noticia: es obligatoria."

# Campo, largo máximo, error si falta (`None` = opcional) y error si es muy largo.
TEXT_FIELD_RULES: tuple[tuple[str, int, str | None, str], ...] = (
    ("title", MAX_TITLE_LENGTH, TITLE_REQUIRED_ERROR, TITLE_TOO_LONG_ERROR),
    ("summary", MAX_SUMMARY_LENGTH, SUMMARY_REQUIRED_ERROR, SUMMARY_TOO_LONG_ERROR),
    ("body", MAX_BODY_LENGTH, BODY_REQUIRED_ERROR, BODY_TOO_LONG_ERROR),
    ("tag_label", MAX_TAG_LABEL_LENGTH, TAG_LABEL_REQUIRED_ERROR, TAG_LABEL_TOO_LONG_ERROR),
    ("place", MAX_PLACE_LENGTH, None, PLACE_TOO_LONG_ERROR),
)


def _validate_news_fields(data: dict[str, Any], *, partial: bool = False) -> dict[str, Any]:
    """Recorta espacios y valida las reglas de negocio de una noticia.

    Con `partial=True` (al editar) valida solo los campos que llegan; los demás no cambian.
    """
    cleaned: dict[str, Any] = {}
    errors: dict[str, list[str]] = {}

    for field, max_length, required_error, too_long_error in TEXT_FIELD_RULES:
        if partial and field not in data:
            continue
        value = data.get(field)
        value = value.strip() if isinstance(value, str) else ""
        # Los formularios `multipart` mandan los saltos de línea como `\r\n`.
        value = value.replace("\r\n", "\n")
        if not value and required_error:
            errors[field] = [required_error]
        elif len(value) > max_length:
            errors[field] = [too_long_error]
        cleaned[field] = value

    if not partial or "tag_color" in data:
        if data.get("tag_color") not in News.TagColor.values:
            errors["tag_color"] = [TAG_COLOR_INVALID_ERROR]
        cleaned["tag_color"] = data.get("tag_color")

    if errors:
        raise ValidationError(errors)
    return cleaned


def _validate_photo(photo: Any) -> Any:
    """La foto es obligatoria: imagen real JPG, PNG o WEBP de hasta 5 MB."""
    if not photo:
        raise ValidationError({"photo": [PHOTO_REQUIRED_ERROR]})
    try:
        validate_image_file(photo)
    except DjangoValidationError as exc:
        raise ValidationError({"photo": exc.messages}) from exc
    return photo


@transaction.atomic
def create_news(*, actor: User, data: dict[str, Any], photo: Any) -> News:
    """Publica una noticia al instante y avisa a quien quiere recibir noticias.

    Solo Refugio verificado, Staff o Admin.
    """
    if not user_has_role(actor, PUBLISHER_ROLES):
        raise PermissionDenied(FORBIDDEN_ERROR_MESSAGE)

    cleaned = _validate_news_fields(data)
    valid_photo = _validate_photo(photo)

    news = News.objects.create(**cleaned, photo=valid_photo, author=actor)
    notify_news_published(news=news)
    return news


def get_public_news_queryset() -> QuerySet[News]:
    """Noticias que puede ver cualquiera, de la más nueva a la más antigua.

    No incluye las dadas de baja. Las de un usuario desactivado se ocultan sin tocar los
    datos: al reactivarlo vuelven solas.
    """
    return (
        News.objects.active()
        .filter(author__is_active=True)
        .select_related("author__role")
        .order_by("-created_at", "-id")
    )


def get_public_news_or_404(*, news_id: int) -> News:
    """Noticia completa; 404 si está dada de baja o su autor está desactivado."""
    return get_object_or_404(get_public_news_queryset(), pk=news_id)


# -- Editar y dar de baja (BK-13b) ------------------------------------------------------


def can_manage_news(*, news: News, actor: Any) -> bool:
    """Cada uno gestiona las suyas mientras pueda publicar; Staff y Admin, todas."""
    if user_has_role(actor, MANAGER_ROLES):
        return True
    return news.author_id == getattr(actor, "pk", None) and user_has_role(actor, PUBLISHER_ROLES)


def _lock_manageable_news(*, news: News, actor: User) -> News:
    """Controla el permiso y bloquea la fila, para no pisar un cambio simultáneo."""
    if not can_manage_news(news=news, actor=actor):
        raise PermissionDenied(FORBIDDEN_ERROR_MESSAGE)
    return get_object_or_404(News.objects.active().select_for_update(), pk=news.pk)


@transaction.atomic
def update_news(*, news: News, actor: User, data: dict[str, Any], photo: Any = None) -> News:
    """Edita los campos que llegan. Si llega una foto, reemplaza a la anterior."""
    locked = _lock_manageable_news(news=news, actor=actor)

    cleaned = _validate_news_fields(data, partial=True)
    if photo is not None:
        cleaned["photo"] = _validate_photo(photo)

    for field, value in cleaned.items():
        setattr(locked, field, value)
    locked.save(update_fields=[*cleaned, "updated_at"])
    return locked


@transaction.atomic
def delete_news(*, news: News, actor: User) -> News:
    """Da de baja la noticia con baja lógica y guarda quién y cuándo."""
    locked = _lock_manageable_news(news=news, actor=actor)
    locked.is_active = False
    locked.deactivated_by = actor
    locked.deactivated_at = timezone.now()
    locked.save(update_fields=["is_active", "deactivated_by", "deactivated_at", "updated_at"])
    return locked


@transaction.atomic
def reactivate_news(*, news: News, actor: User) -> News:
    """Vuelve a mostrar una noticia y vacía quién la dio de baja y cuándo.

    Solo Staff o Admin; se usa desde el admin de Django (la API no reactiva).
    """
    if not user_has_role(actor, MANAGER_ROLES):
        raise PermissionDenied(FORBIDDEN_ERROR_MESSAGE)
    locked = News.objects.select_for_update().get(pk=news.pk)
    locked.is_active = True
    locked.deactivated_by = None
    locked.deactivated_at = None
    locked.save(update_fields=["is_active", "deactivated_by", "deactivated_at", "updated_at"])
    return locked
