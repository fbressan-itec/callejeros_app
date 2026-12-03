"""Servicios de negocio de los comentarios de alertas y noticias (BK-10)."""

from typing import Any

from django.db import transaction
from django.db.models import Q, QuerySet
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.alerts.models import Alert
from apps.alerts.services import MODERATOR_ROLES, get_visible_alert_or_404
from apps.comments.models import Comment, visible_comments_filter
from apps.news.models import News
from apps.news.services import get_public_news_or_404, get_public_news_queryset
from apps.notifications.services import notify_alert_commented, notify_comment_hidden
from apps.users.models import RoleCode, User
from apps.users.permissions import FORBIDDEN_ERROR_MESSAGE, user_has_role

MAX_TEXT_LENGTH = Comment._meta.get_field("text").max_length

TEXT_REQUIRED_ERROR = "Escribí un comentario."
TEXT_TOO_LONG_ERROR = f"El comentario no puede superar los {MAX_TEXT_LENGTH} caracteres."
ALERT_RESOLVED_ERROR = "La alerta está resuelta: ya no recibe comentarios nuevos ni cambios."
ALERT_NOT_PUBLIC_ERROR = "La alerta no está visible: no recibe comentarios nuevos ni cambios."


# -- Datos del autor --------------------------------------------------------------------


def get_author_display_name(author: User) -> str:
    """Nombre corto que ven los demás: nombre e inicial del apellido ("Carla M.").

    Un Refugio verificado es una institución, no una persona: se muestra completo.
    """
    if author.role.code == RoleCode.VERIFIED_SHELTER:
        return f"{author.first_name} {author.last_name}".strip()
    initial = author.last_name.strip()[:1].upper()
    return f"{author.first_name} {initial}." if initial else author.first_name


def get_author_photo(author: User) -> str | None:
    """Foto del autor, o `None` si no tiene o si eligió no mostrarla en los comentarios."""
    preferences = getattr(author, "preferences", None)
    if preferences is not None and not preferences.show_photo_in_comments:
        return None
    return author.photo or None


# -- Leer y comentar (BK-10a) -----------------------------------------------------------


def _is_public_alert(alert: Alert) -> bool:
    return not alert.is_hidden and alert.published_by.is_active


def get_alert_for_comments_or_404(*, alert_id: int, viewer: Any) -> Alert:
    """Alerta cuyos comentarios puede leer `viewer`.

    Si está oculta o su autor está desactivado, solo los leen Staff y Admin (ni siquiera
    el autor de la alerta).
    """
    alert = get_visible_alert_or_404(alert_id=alert_id, viewer=viewer)
    if not _is_public_alert(alert) and not user_has_role(viewer, MODERATOR_ROLES):
        raise Http404
    return alert


def get_news_for_comments_or_404(*, news_id: int) -> News:
    """Noticia cuyos comentarios se pueden leer; 404 si la noticia no se ve."""
    return get_public_news_or_404(news_id=news_id)


def get_visible_comments_queryset(
    *,
    alert: Alert | None = None,
    news: News | None = None,
) -> QuerySet[Comment]:
    """Comentarios visibles de una alerta o de una noticia, del más viejo al más nuevo."""
    target = {"alert": alert} if alert is not None else {"news": news}
    return (
        Comment.objects.filter(visible_comments_filter(), **target)
        .select_related("author__role", "author__preferences")
        .order_by("created_at", "id")
    )


def _clean_text(text: Any) -> str:
    cleaned = text.strip() if isinstance(text, str) else ""
    # Algunos clientes mandan los saltos de línea como `\r\n`: cuentan como uno solo.
    cleaned = cleaned.replace("\r\n", "\n")
    if not cleaned:
        raise ValidationError({"text": [TEXT_REQUIRED_ERROR]})
    if len(cleaned) > MAX_TEXT_LENGTH:
        raise ValidationError({"text": [TEXT_TOO_LONG_ERROR]})
    return cleaned


def _ensure_active_user(actor: Any) -> None:
    if not actor or not actor.is_authenticated or not actor.is_active:
        raise PermissionDenied(FORBIDDEN_ERROR_MESSAGE)


def _lock_open_target(*, alert_id: int | None, news_id: int | None) -> None:
    """Bloquea la alerta o la noticia y controla que admita comentarios.

    Se vuelve a leer de la base: pudo cambiar entre la consulta de la vista y este momento.
    """
    if alert_id is None:
        get_object_or_404(get_public_news_queryset().select_for_update(of=("self",)), pk=news_id)
        return
    locked = get_object_or_404(
        Alert.objects.active().select_related("published_by").select_for_update(of=("self",)),
        pk=alert_id,
    )
    if not _is_public_alert(locked):
        raise ValidationError({"detail": [ALERT_NOT_PUBLIC_ERROR]})
    if locked.status == Alert.Status.RESOLVED:
        raise ValidationError({"detail": [ALERT_RESOLVED_ERROR]})


@transaction.atomic
def create_comment(
    *,
    actor: User,
    text: str,
    alert: Alert | None = None,
    news: News | None = None,
) -> Comment:
    """Publica un comentario al instante (sin revisión previa) en una alerta o una noticia.

    Exige cuenta activa, con cualquier rol.
    """
    _ensure_active_user(actor)
    cleaned = _clean_text(text)
    _lock_open_target(
        alert_id=alert.pk if alert is not None else None,
        news_id=news.pk if news is not None else None,
    )
    comment = Comment.objects.create(author=actor, text=cleaned, alert=alert, news=news)
    # Los comentarios en noticias no avisan, y comentar la propia alerta tampoco (BK-10d).
    if alert is not None and alert.published_by_id != actor.pk:
        notify_alert_commented(comment=comment)
    return comment


# -- Editar y borrar (BK-10b) -----------------------------------------------------------

NOT_AUTHOR_ERROR = "Solo quien escribió el comentario puede editarlo o borrarlo."


def get_visible_comment_or_404(*, comment_id: int, viewer: Any) -> Comment:
    """Comentario visible de una alerta o una noticia que `viewer` puede ver."""
    comment = get_object_or_404(
        Comment.objects.filter(visible_comments_filter()).select_related(
            "author__role", "author__preferences"
        ),
        pk=comment_id,
    )
    if comment.alert_id is not None:
        get_alert_for_comments_or_404(alert_id=comment.alert_id, viewer=viewer)
    else:
        get_news_for_comments_or_404(news_id=comment.news_id)
    return comment


def _lock_own_comment(*, comment: Comment, actor: User) -> Comment:
    """Controla que sea del autor y bloquea la fila, para no pisar un cambio simultáneo.

    Staff y Admin moderan ocultando: no editan ni borran comentarios ajenos. Uno ya
    oculto o borrado no se toca.
    """
    _ensure_active_user(actor)
    if comment.author_id != actor.pk:
        raise PermissionDenied(NOT_AUTHOR_ERROR)
    return get_object_or_404(
        Comment.objects.filter(visible_comments_filter())
        .select_related("author__role")
        .select_for_update(of=("self",)),
        pk=comment.pk,
    )


@transaction.atomic
def update_comment(*, comment: Comment, actor: User, text: str) -> Comment:
    """El autor edita el texto, sin límite de tiempo, mientras se pueda comentar ahí."""
    locked = _lock_own_comment(comment=comment, actor=actor)
    cleaned = _clean_text(text)
    _lock_open_target(alert_id=locked.alert_id, news_id=locked.news_id)
    locked.text = cleaned
    locked.save(update_fields=["text", "updated_at"])
    return locked


@transaction.atomic
def delete_comment(*, comment: Comment, actor: User) -> Comment:
    """El autor borra su comentario con baja lógica (también en una alerta resuelta)."""
    locked = _lock_own_comment(comment=comment, actor=actor)
    get_visible_comment_or_404(comment_id=locked.pk, viewer=actor)
    locked.deactivate()
    return locked


# -- Moderación de Staff (BK-10c) -------------------------------------------------------

INVALID_HIDDEN_FILTER_ERROR = "El filtro de ocultos debe ser true o false."
INVALID_TARGET_FILTER_ERROR = "El filtro de origen debe ser alert o news."
MAX_HIDDEN_REASON_LENGTH = Comment._meta.get_field("hidden_reason").max_length
ALREADY_HIDDEN_ERROR = "El comentario ya está oculto."
HIDDEN_REASON_TOO_LONG_ERROR = (
    f"El motivo no puede superar los {MAX_HIDDEN_REASON_LENGTH} caracteres."
)
# Genérico a propósito, como en las alertas: no se le dan explicaciones a quien publica
# contenido malicioso.
DEFAULT_HIDDEN_REASON = (
    "Tu comentario fue ocultado porque no cumple con las pautas de Callejeros Río Cuarto."
)

HIDDEN_FILTERS = {"true": True, "false": False}
TARGET_FILTERS = {"alert": Q(alert__isnull=False), "news": Q(news__isnull=False)}


def _ensure_moderator(actor: Any) -> None:
    if not user_has_role(actor, MODERATOR_ROLES):
        raise PermissionDenied(FORBIDDEN_ERROR_MESSAGE)


def _moderable_comments_queryset() -> QuerySet[Comment]:
    """Comentarios no borrados, sin los de alertas borradas ni noticias dadas de baja."""
    return (
        Comment.objects.active()
        .exclude(alert__is_active=False)
        .exclude(news__is_active=False)
        .select_related("author__role", "author__preferences", "hidden_by__role", "alert", "news")
    )


def get_moderation_queryset(
    *,
    actor: User,
    hidden: str | None = None,
    target: str | None = None,
) -> QuerySet[Comment]:
    """Lista de moderación del panel de Staff, del más nuevo al más viejo.

    Incluye los ocultos y los de usuarios desactivados. El permiso se repite acá además
    de en la vista.
    """
    _ensure_moderator(actor)

    errors: dict[str, list[str]] = {}
    hidden = (hidden or "").strip().lower()
    if hidden and hidden not in HIDDEN_FILTERS:
        errors["hidden"] = [INVALID_HIDDEN_FILTER_ERROR]
    if target and target not in TARGET_FILTERS:
        errors["target"] = [INVALID_TARGET_FILTER_ERROR]
    if errors:
        raise ValidationError(errors)

    queryset = _moderable_comments_queryset()
    if hidden:
        queryset = queryset.filter(is_hidden=HIDDEN_FILTERS[hidden])
    if target:
        queryset = queryset.filter(TARGET_FILTERS[target])
    return queryset.order_by("-created_at", "-id")


@transaction.atomic
def hide_comment(*, comment_id: int, actor: User, reason: str = "") -> Comment:
    """Staff o Admin ocultan un comentario de cualquiera. Ocultar es final.

    Guarda quién, cuándo y el motivo; si no se escribe, se guarda uno genérico.
    """
    _ensure_moderator(actor)
    cleaned_reason = reason.strip() if isinstance(reason, str) else ""
    if len(cleaned_reason) > MAX_HIDDEN_REASON_LENGTH:
        raise ValidationError({"reason": [HIDDEN_REASON_TOO_LONG_ERROR]})

    # Bloquea la fila: si dos personas lo ocultan a la vez, la segunda recibe el error.
    locked = get_object_or_404(
        _moderable_comments_queryset().select_for_update(of=("self",)),
        pk=comment_id,
    )
    if locked.is_hidden:
        raise ValidationError({"detail": [ALREADY_HIDDEN_ERROR]})

    locked.is_hidden = True
    locked.hidden_by = actor
    locked.hidden_reason = cleaned_reason or DEFAULT_HIDDEN_REASON
    locked.hidden_at = timezone.now()
    locked.save(
        update_fields=["is_hidden", "hidden_by", "hidden_reason", "hidden_at", "updated_at"]
    )
    # Nadie recibe avisos de lo que hace uno mismo (BK-10d).
    if actor.pk != locked.author_id:
        notify_comment_hidden(comment=locked)
    return locked
