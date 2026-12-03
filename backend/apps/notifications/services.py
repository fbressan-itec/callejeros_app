"""Servicios de negocio del centro de notificaciones (BK-08)."""

from typing import TYPE_CHECKING

from django.db import transaction
from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.core.review import DEFAULT_REJECT_NOTE
from apps.notifications.models import Notification
from apps.users.models import User, UserPreferences
from apps.users.permissions import FORBIDDEN_ERROR_MESSAGE

if TYPE_CHECKING:
    from apps.adoptions.models import AdoptionRequest
    from apps.alerts.models import Alert
    from apps.comments.models import Comment
    from apps.news.models import News
    from apps.pets.models import Pet

MAX_TITLE_LENGTH = 200
MAX_LINK_LENGTH = 255

TITLE_REQUIRED_ERROR = "El título de la notificación es obligatorio."
TITLE_TOO_LONG_ERROR = f"El título no puede superar los {MAX_TITLE_LENGTH} caracteres."
TEXT_REQUIRED_ERROR = "El texto de la notificación es obligatorio."
INVALID_TAG_ERROR = "Etiqueta de notificación inválida."
LINK_TOO_LONG_ERROR = f"El enlace no puede superar los {MAX_LINK_LENGTH} caracteres."
INVALID_IS_READ_FILTER_ERROR = "El filtro is_read debe ser true o false."
INVALID_PREFERENCE_FIELD_ERROR = "Preferencia de notificación inválida."

TAG_PREFERENCE_MAP: dict[str, str] = {
    Notification.Tag.POST: "notify_requests_and_posts",
    Notification.Tag.ADOPTION: "notify_requests_and_posts",
    Notification.Tag.URGENT: "notify_nearby_alerts",
    Notification.Tag.SPONSORSHIP: "notify_sponsored_updates",
    Notification.Tag.COMMUNITY: "notify_news_and_events",
    Notification.Tag.FUNDRAISING: "notify_news_and_events",
}

VALID_PREFERENCE_FIELDS = frozenset(
    {
        "notify_requests_and_posts",
        "notify_nearby_alerts",
        "notify_sponsored_updates",
        "notify_news_and_events",
    }
)


def _ensure_authenticated_active_user(actor: User) -> None:
    if not actor or not actor.is_authenticated or not getattr(actor, "is_active", False):
        raise PermissionDenied(FORBIDDEN_ERROR_MESSAGE)


def _recipient_allows_notification(
    recipient: User,
    *,
    tag: str,
    preference_field: str | None = None,
) -> bool:
    """Evalúa si las preferencias de `recipient` permiten crear esta notificación."""
    field_name = preference_field or TAG_PREFERENCE_MAP.get(tag)
    if not field_name:
        return True

    enabled = (
        UserPreferences.objects.filter(user=recipient).values_list(field_name, flat=True).first()
    )
    if enabled is None:
        return True
    return bool(enabled)


@transaction.atomic
def create_notification(
    *,
    recipient: User,
    title: str,
    text: str,
    tag: str,
    link: str = "",
    preference_field: str | None = None,
) -> Notification | None:
    """Crea una notificación respetando `UserPreferences` y el estado activo del destinatario.

    Si el destinatario está inactivo o tiene desactivada la preferencia asociada,
    no crea la fila y devuelve `None`.
    """
    cleaned_title = title.strip() if isinstance(title, str) else ""
    cleaned_text = text.strip() if isinstance(text, str) else ""
    cleaned_link = link.strip() if isinstance(link, str) else ""

    errors: dict[str, list[str]] = {}
    if not cleaned_title:
        errors["title"] = [TITLE_REQUIRED_ERROR]
    elif len(cleaned_title) > MAX_TITLE_LENGTH:
        errors["title"] = [TITLE_TOO_LONG_ERROR]

    if not cleaned_text:
        errors["text"] = [TEXT_REQUIRED_ERROR]

    if tag not in Notification.Tag.values:
        errors["tag"] = [INVALID_TAG_ERROR]

    if len(cleaned_link) > MAX_LINK_LENGTH:
        errors["link"] = [LINK_TOO_LONG_ERROR]

    if preference_field is not None and preference_field not in VALID_PREFERENCE_FIELDS:
        errors["preference_field"] = [INVALID_PREFERENCE_FIELD_ERROR]

    if errors:
        raise ValidationError(errors)

    if not recipient or not getattr(recipient, "is_active", False):
        return None

    if not _recipient_allows_notification(
        recipient,
        tag=tag,
        preference_field=preference_field,
    ):
        return None

    return Notification.objects.create(
        recipient=recipient,
        title=cleaned_title,
        text=cleaned_text,
        tag=tag,
        link=cleaned_link,
        is_read=False,
        read_at=None,
        is_active=True,
    )


def parse_is_read_filter(raw_value: str | None) -> bool | None:
    """Convierte el parámetro `?is_read=true|false` a booleano o lanza `ValidationError`."""
    if raw_value is None or raw_value == "":
        return None
    normalized = raw_value.strip().lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    raise ValidationError({"is_read": [INVALID_IS_READ_FILTER_ERROR]})


def get_user_notifications_queryset(
    *,
    actor: User,
    is_read_filter: str | None = None,
    tag_filter: str | None = None,
) -> QuerySet[Notification]:
    """Devuelve las notificaciones activas de `actor`, de la más reciente a la más antigua."""
    _ensure_authenticated_active_user(actor)

    queryset = Notification.objects.active().filter(recipient=actor)

    is_read = parse_is_read_filter(is_read_filter)
    if is_read is not None:
        queryset = queryset.filter(is_read=is_read)

    if tag_filter:
        if tag_filter not in Notification.Tag.values:
            raise ValidationError({"tag": [INVALID_TAG_ERROR]})
        queryset = queryset.filter(tag=tag_filter)

    return queryset.order_by("-created_at", "-id")


def get_unread_notifications_count(*, actor: User) -> int:
    """Cuenta las notificaciones activas sin leer de `actor` (usa el índice compuesto)."""
    _ensure_authenticated_active_user(actor)
    return Notification.objects.active().filter(recipient=actor, is_read=False).count()


@transaction.atomic
def mark_notification_as_read(*, notification_id: int, actor: User) -> Notification:
    """Marca como leída una notificación propia activa (idempotente; 404 si es ajena)."""
    _ensure_authenticated_active_user(actor)

    notification = get_object_or_404(
        Notification.objects.select_for_update().active().filter(recipient=actor),
        pk=notification_id,
    )
    if notification.is_read:
        return notification

    notification.is_read = True
    notification.read_at = timezone.now()
    notification.save(update_fields=["is_read", "read_at", "updated_at"])
    return notification


@transaction.atomic
def mark_all_notifications_as_read(*, actor: User) -> int:
    """Marca como leídas todas las notificaciones activas sin leer de `actor`."""
    _ensure_authenticated_active_user(actor)

    now = timezone.now()
    return (
        Notification.objects.active()
        .filter(recipient=actor, is_read=False)
        .update(is_read=True, read_at=now, updated_at=now)
    )


# -- Notificaciones automáticas por eventos (BK-08b) --------------------------


def notify_pet_approved(*, pet: "Pet") -> Notification | None:
    """Avisa al autor que su publicación de mascota fue aprobada y ya está en el catálogo."""
    published_word = "publicada" if pet.sex == "female" else "publicado"
    return create_notification(
        recipient=pet.published_by,
        title=f"¡{pet.name} ya está {published_word}!",
        text="Un voluntario aprobó tu publicación y ya aparece en el catálogo de adopción.",
        tag=Notification.Tag.POST,
        link=f"/mascotas/{pet.pk}",
        preference_field="notify_requests_and_posts",
    )


def notify_pet_rejected(*, pet: "Pet", reason: str = "") -> Notification | None:
    """Avisa al autor que su publicación fue rechazada, con motivo y aclaración de recarga."""
    cleaned_reason = (reason.strip() if isinstance(reason, str) else "") or DEFAULT_REJECT_NOTE
    cleaned_reason = cleaned_reason.rstrip(".")
    return create_notification(
        recipient=pet.published_by,
        title=f"Tu publicación de {pet.name} no fue aprobada",
        text=f"Motivo: {cleaned_reason}. Para volver a publicarla, cargala de nuevo.",
        tag=Notification.Tag.POST,
        link="/mis-publicaciones",
        preference_field="notify_requests_and_posts",
    )


def notify_adoption_request_created(
    *,
    adoption_request: "AdoptionRequest",
) -> Notification | None:
    """Confirma al solicitante que se recibió su solicitud de adopción."""
    return create_notification(
        recipient=adoption_request.applicant,
        title=f"Recibimos tu solicitud para adoptar a {adoption_request.pet.name}",
        text=(
            "Un voluntario está revisando tu cuestionario. Te avisamos acá cuando haya respuesta."
        ),
        tag=Notification.Tag.ADOPTION,
        link=f"/solicitudes/{adoption_request.pk}",
        preference_field="notify_requests_and_posts",
    )


def notify_adoption_request_approved(
    *,
    adoption_request: "AdoptionRequest",
) -> Notification | None:
    """Avisa al solicitante que su solicitud fue aprobada y ya puede ver el contacto."""
    return create_notification(
        recipient=adoption_request.applicant,
        title=f"¡Tu solicitud para adoptar a {adoption_request.pet.name} fue aprobada!",
        text="Mirá los datos de contacto para coordinar el encuentro.",
        tag=Notification.Tag.ADOPTION,
        link=f"/solicitudes/{adoption_request.pk}",
        preference_field="notify_requests_and_posts",
    )


def notify_adoption_request_rejected(
    *,
    adoption_request: "AdoptionRequest",
) -> Notification | None:
    """Avisa al solicitante que su solicitud fue desaprobada, incluyendo el motivo."""
    cleaned_reason = (adoption_request.rejection_reason or "").strip().rstrip(".")
    if cleaned_reason:
        text = (
            f"Esta vez no pudimos aprobarla: {cleaned_reason}. "
            "Te contamos cómo seguir en el detalle de tu solicitud."
        )
    else:
        text = "Esta vez no pudimos aprobarla. Te contamos por qué y cómo seguir."
    return create_notification(
        recipient=adoption_request.applicant,
        title=f"Respuesta a tu solicitud para {adoption_request.pet.name}",
        text=text,
        tag=Notification.Tag.ADOPTION,
        link=f"/solicitudes/{adoption_request.pk}",
        preference_field="notify_requests_and_posts",
    )


def notify_alert_hidden(*, alert: "Alert") -> Notification | None:
    """Avisa al autor que Staff ocultó su alerta, con el motivo (BK-09d)."""
    reason = (alert.hidden_reason or "").strip().rstrip(".")
    return create_notification(
        recipient=alert.published_by,
        title=f"Ocultamos tu alerta «{alert.title}»",
        text=f"Motivo: {reason}. Ya no se ve en el listado ni en el mapa.",
        tag=Notification.Tag.POST,
        link="/mis-alertas",
        preference_field="notify_requests_and_posts",
    )


def notify_alert_resolved_by_staff(*, alert: "Alert") -> Notification | None:
    """Avisa al autor que Staff o Admin marcó su alerta como resuelta (BK-09d)."""
    return create_notification(
        recipient=alert.published_by,
        title=f"Tu alerta «{alert.title}» se marcó como resuelta",
        text=(
            "El equipo de Callejeros la marcó como resuelta: ya no aparece en el mapa. "
            "¡Gracias por avisar!"
        ),
        tag=Notification.Tag.POST,
        link=f"/alertas/{alert.pk}",
        preference_field="notify_requests_and_posts",
    )


NEWS_NOTIFICATION_BATCH_SIZE = 500


def notify_news_published(*, news: "News") -> int:
    """Avisa de una noticia nueva y devuelve cuántos avisos creó (BK-13c).

    Les llega a los usuarios activos con la preferencia "noticias y eventos" activada, menos
    al autor. Sin preferencias guardadas se avisa igual, como en `create_notification`. Las
    filas se crean en bloque, para no hacer varias consultas por cada usuario.
    """
    recipients = (
        User.objects.filter(is_active=True)
        .exclude(pk=news.author_id)
        .exclude(preferences__notify_news_and_events=False)
    )
    created = Notification.objects.bulk_create(
        [
            Notification(
                recipient=recipient,
                title=f"Nueva noticia: {news.title}",
                text=news.summary,
                tag=Notification.Tag.COMMUNITY,
                link=f"/noticias/{news.pk}",
            )
            for recipient in recipients
        ],
        batch_size=NEWS_NOTIFICATION_BATCH_SIZE,
    )
    return len(created)


# -- Avisos de comentarios (BK-10d) -----------------------------------------------------


def notify_comment_hidden(*, comment: "Comment") -> Notification | None:
    """Avisa al autor que Staff ocultó su comentario, con el motivo (no quién lo ocultó)."""
    target = comment.alert or comment.news
    section = "alertas" if comment.alert_id is not None else "noticias"
    reason = (comment.hidden_reason or "").strip().rstrip(".")
    return create_notification(
        recipient=comment.author,
        title=f"Ocultamos tu comentario en «{target.title}»",
        text=f"Motivo: {reason}. Ya no se ve en la página.",
        tag=Notification.Tag.POST,
        link=f"/{section}/{target.pk}",
        preference_field="notify_requests_and_posts",
    )


def notify_alert_commented(*, comment: "Comment") -> Notification | None:
    """Avisa a quien publicó la alerta que hay comentarios nuevos.

    Si ya tiene este aviso sin leer para la misma alerta, no suma otro.
    """
    alert = comment.alert
    title = f"Hay comentarios nuevos en tu alerta «{alert.title}»"
    link = f"/alertas/{alert.pk}"
    already_pending = Notification.objects.active().filter(
        recipient=alert.published_by, is_read=False, title=title, link=link
    )
    if already_pending.exists():
        return None
    return create_notification(
        recipient=alert.published_by,
        title=title,
        text="Entrá a la alerta para leerlos y seguir el caso.",
        tag=Notification.Tag.POST,
        link=link,
        preference_field="notify_requests_and_posts",
    )
