"""Servicios de negocio de Alerta Callejeros (BK-09)."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Count, QuerySet
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.alerts.models import COORDINATE_DECIMAL_PLACES, Alert
from apps.comments.models import visible_comments_filter
from apps.core.validators import validate_image_file
from apps.notifications.services import notify_alert_hidden, notify_alert_resolved_by_staff
from apps.users.models import RoleCode, User
from apps.users.permissions import FORBIDDEN_ERROR_MESSAGE, user_has_role

MAX_TITLE_LENGTH = Alert._meta.get_field("title").max_length
MAX_LOCATION_LENGTH = Alert._meta.get_field("location_text").max_length
MAX_DESCRIPTION_LENGTH = Alert._meta.get_field("description").max_length
MAX_CONTACT_PHONE_LENGTH = Alert._meta.get_field("contact_phone").max_length

# 3 decimales = unos 100 m: nivel cuadra (privacidad de quien reporta).
COORDINATE_STEP = Decimal(1).scaleb(-COORDINATE_DECIMAL_PLACES)
LATITUDE_LIMIT = Decimal("90")
LONGITUDE_LIMIT = Decimal("180")

MODERATOR_ROLES = frozenset({RoleCode.STAFF, RoleCode.ADMIN})

TITLE_REQUIRED_ERROR = "El título es obligatorio."
TITLE_TOO_LONG_ERROR = f"El título no puede superar los {MAX_TITLE_LENGTH} caracteres."
LOCATION_REQUIRED_ERROR = "Indicá la ubicación (calle, barrio o referencia)."
LOCATION_TOO_LONG_ERROR = f"La ubicación no puede superar los {MAX_LOCATION_LENGTH} caracteres."
DESCRIPTION_REQUIRED_ERROR = "La descripción es obligatoria."
DESCRIPTION_TOO_LONG_ERROR = (
    f"La descripción no puede superar los {MAX_DESCRIPTION_LENGTH} caracteres."
)
CONTACT_PHONE_REQUIRED_ERROR = "El teléfono de contacto es obligatorio."
CONTACT_PHONE_TOO_LONG_ERROR = (
    f"El teléfono no puede superar los {MAX_CONTACT_PHONE_LENGTH} caracteres."
)
SITUATION_INVALID_ERROR = "Elegí una situación válida: Perdido, Avistado o Emergencia."
SPECIES_INVALID_ERROR = "Elegí una especie válida: perro, gato u otro animal."
COORDINATES_REQUIRED_ERROR = 'Marcá el punto en el mapa o usá "mi ubicación".'
LATITUDE_INVALID_ERROR = "La latitud tiene que estar entre -90 y 90."
LONGITUDE_INVALID_ERROR = "La longitud tiene que estar entre -180 y 180."
PHOTO_REQUIRED_ERROR = (
    "Subí una foto del animal: es obligatoria para que los vecinos lo puedan reconocer."
)

# Campos de texto: se recortan espacios y se validan obligatorios y largos máximos.
TEXT_FIELD_RULES: tuple[tuple[str, int, str, str], ...] = (
    ("title", MAX_TITLE_LENGTH, TITLE_REQUIRED_ERROR, TITLE_TOO_LONG_ERROR),
    ("location_text", MAX_LOCATION_LENGTH, LOCATION_REQUIRED_ERROR, LOCATION_TOO_LONG_ERROR),
    (
        "description",
        MAX_DESCRIPTION_LENGTH,
        DESCRIPTION_REQUIRED_ERROR,
        DESCRIPTION_TOO_LONG_ERROR,
    ),
    (
        "contact_phone",
        MAX_CONTACT_PHONE_LENGTH,
        CONTACT_PHONE_REQUIRED_ERROR,
        CONTACT_PHONE_TOO_LONG_ERROR,
    ),
)


def round_coordinate(value: Any) -> Decimal:
    """Redondea una coordenada a 3 decimales (nivel cuadra).

    Pasa por `str` para no arrastrar los errores de los `float` (por ejemplo, 0.1 + 0.2).
    Lanza `InvalidOperation` si el valor no es un número.
    """
    return Decimal(str(value)).quantize(COORDINATE_STEP, rounding=ROUND_HALF_UP)


def _clean_coordinate(
    value: Any,
    *,
    limit: Decimal,
    invalid_error: str,
) -> tuple[Decimal | None, str | None]:
    """Devuelve la coordenada redondeada o el mensaje de error que corresponde."""
    if value is None or value == "":
        return None, COORDINATES_REQUIRED_ERROR
    try:
        rounded = round_coordinate(value)
    except (InvalidOperation, ValueError, TypeError):
        return None, invalid_error
    if not rounded.is_finite() or abs(rounded) > limit:
        return None, invalid_error
    return rounded, None


def _validate_alert_fields(data: dict[str, Any], *, partial: bool = False) -> dict[str, Any]:
    """Normaliza y valida las reglas de negocio de una alerta.

    Con `partial=True` (al editar) valida solo los campos que llegan; los demás no cambian.
    """
    cleaned: dict[str, Any] = {}
    errors: dict[str, list[str]] = {}

    def should_check(field: str) -> bool:
        return not partial or field in data

    for field, max_length, required_error, too_long_error in TEXT_FIELD_RULES:
        if not should_check(field):
            continue
        value = data.get(field)
        value = value.strip() if isinstance(value, str) else ""
        if not value:
            errors[field] = [required_error]
        elif len(value) > max_length:
            errors[field] = [too_long_error]
        cleaned[field] = value

    for field, choices, invalid_error in (
        ("situation", Alert.Situation.values, SITUATION_INVALID_ERROR),
        ("species", Alert.Species.values, SPECIES_INVALID_ERROR),
    ):
        if not should_check(field):
            continue
        if data.get(field) not in choices:
            errors[field] = [invalid_error]
        cleaned[field] = data.get(field)

    for field, limit, invalid_error in (
        ("latitude", LATITUDE_LIMIT, LATITUDE_INVALID_ERROR),
        ("longitude", LONGITUDE_LIMIT, LONGITUDE_INVALID_ERROR),
    ):
        if not should_check(field):
            continue
        rounded, error = _clean_coordinate(
            data.get(field),
            limit=limit,
            invalid_error=invalid_error,
        )
        if error:
            errors[field] = [error]
        cleaned[field] = rounded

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


def can_see_contact_phone(*, alert: Alert, viewer: Any) -> bool:
    """El teléfono de una alerta es público, salvo que el autor apagó `show_phone_in_alerts`.

    Aunque esté apagado, lo siguen viendo el autor y Staff o Admin (para moderar).
    """
    if viewer is not None and getattr(viewer, "is_authenticated", False):
        if viewer.pk == alert.published_by_id or user_has_role(viewer, MODERATOR_ROLES):
            return True
    preferences = getattr(alert.published_by, "preferences", None)
    return preferences is None or preferences.show_phone_in_alerts


@transaction.atomic
def create_alert(*, actor: User, data: dict[str, Any], photo: Any) -> Alert:
    """Publica una alerta al instante (sin revisión previa): Staff la modera después.

    Publicar exige cuenta activa. Las coordenadas se guardan redondeadas a nivel cuadra.
    """
    if not actor or not actor.is_authenticated or not actor.is_active:
        raise PermissionDenied(FORBIDDEN_ERROR_MESSAGE)

    cleaned = _validate_alert_fields(data)
    valid_photo = _validate_photo(photo)

    return Alert.objects.create(
        **cleaned,
        photo=valid_photo,
        status=Alert.Status.OPEN,
        published_by=actor,
        is_active=True,
    )


# -- Contador de comentarios (BK-10a) ---------------------------------------------------


def _with_comments_count(queryset: QuerySet[Alert]) -> QuerySet[Alert]:
    """Suma `comments_count` en la misma consulta (sin una consulta por alerta)."""
    return queryset.annotate(
        comments_count=Count("comments", filter=visible_comments_filter("comments__"))
    )


def get_comments_count(alert: Alert) -> int:
    """Cantidad de comentarios visibles; usa el valor de la consulta si ya lo trae."""
    annotated = getattr(alert, "comments_count", None)
    if annotated is not None:
        return annotated
    return alert.comments.filter(visible_comments_filter()).count()


# -- Consultas públicas: listado, mapa y ficha (BK-09a) ---------------------------------

INVALID_SITUATION_FILTER_ERROR = "Filtro de situación inválido: usá lost, sighted o emergency."
INVALID_STATUS_FILTER_ERROR = "Filtro de estado inválido: usá open o resolved."


def _public_alerts_queryset() -> QuerySet[Alert]:
    """Alertas que puede ver cualquiera: no borradas, no ocultas y de usuarios activos.

    Las de un usuario desactivado se ocultan sin tocar sus datos (como sus mascotas):
    al reactivarlo vuelven a aparecer solas.
    """
    return (
        Alert.objects.active()
        .filter(is_hidden=False, published_by__is_active=True)
        .select_related("published_by__role", "published_by__preferences")
    )


def get_public_alerts_queryset(
    *,
    situation: str | None = None,
    status: str | None = None,
) -> QuerySet[Alert]:
    """Listado público, de la más reciente a la más antigua.

    Por defecto trae solo las abiertas; con `status=resolved`, solo las resueltas
    (no se mezclan). `situation` filtra por Perdido, Avistado o Emergencia.
    """
    errors: dict[str, list[str]] = {}
    if situation and situation not in Alert.Situation.values:
        errors["situation"] = [INVALID_SITUATION_FILTER_ERROR]
    if status and status not in Alert.Status.values:
        errors["status"] = [INVALID_STATUS_FILTER_ERROR]
    if errors:
        raise ValidationError(errors)

    queryset = _with_comments_count(_public_alerts_queryset()).filter(
        status=status or Alert.Status.OPEN
    )
    if situation:
        queryset = queryset.filter(situation=situation)
    return queryset.order_by("-created_at", "-id")


def get_map_alerts_queryset() -> QuerySet[Alert]:
    """Marcadores del mapa: solo las alertas abiertas (una resuelta sale del mapa)."""
    return (
        _public_alerts_queryset()
        .filter(status=Alert.Status.OPEN)
        # El marcador no necesita al autor: se saca el `select_related` y se piden solo
        # las columnas del marcador (el mapa trae todas las abiertas, sin paginar).
        .select_related(None)
        .only("id", "title", "situation", "latitude", "longitude", "created_at")
        .order_by("-created_at", "-id")
    )


def get_visible_alert_or_404(*, alert_id: int, viewer: Any) -> Alert:
    """Ficha de una alerta (abierta o resuelta).

    Una alerta borrada por su autor no existe para nadie. Una oculta por Staff, o de un
    usuario desactivado, solo la ven su autor y Staff o Admin; para el resto, 404.
    """
    alert = get_object_or_404(
        Alert.objects.active().select_related("published_by__role", "published_by__preferences"),
        pk=alert_id,
    )
    if alert.is_hidden or not alert.published_by.is_active:
        is_author = (
            getattr(viewer, "is_authenticated", False) and viewer.pk == alert.published_by_id
        )
        if not (is_author or user_has_role(viewer, MODERATOR_ROLES)):
            raise Http404
    return alert


# -- Alertas propias (BK-09b) -----------------------------------------------------------


def get_my_alerts_queryset(*, actor: User, status: str | None = None) -> QuerySet[Alert]:
    """Lista "Mis alertas": las propias no borradas, de la más reciente a la más antigua.

    Incluye las abiertas, las resueltas y las ocultas por Staff (el autor ve el motivo).
    `status` filtra opcionalmente por `open` o `resolved`.
    """
    if not actor or not actor.is_authenticated or not actor.is_active:
        raise PermissionDenied(FORBIDDEN_ERROR_MESSAGE)
    if status and status not in Alert.Status.values:
        raise ValidationError({"status": [INVALID_STATUS_FILTER_ERROR]})

    queryset = (
        _with_comments_count(Alert.objects.active())
        .filter(published_by=actor)
        .select_related("published_by__role", "published_by__preferences")
    )
    if status:
        queryset = queryset.filter(status=status)
    return queryset.order_by("-created_at", "-id")


NOT_AUTHOR_ERROR = "Solo quien publicó la alerta puede editarla o borrarla."
RESOLVED_NOT_EDITABLE_ERROR = "Una alerta resuelta ya no se puede editar."
HIDDEN_NOT_EDITABLE_ERROR = "Una alerta ocultada por Staff ya no se puede editar."

EDITABLE_ALERT_FIELDS = frozenset(
    {
        "title",
        "situation",
        "species",
        "location_text",
        "latitude",
        "longitude",
        "description",
        "contact_phone",
    }
)


def _ensure_is_author(alert: Alert, actor: User) -> None:
    """Editar y borrar son solo del autor (Staff modera ocultando, no editando)."""
    if not actor or not actor.is_authenticated or not actor.is_active:
        raise PermissionDenied(FORBIDDEN_ERROR_MESSAGE)
    if alert.published_by_id != actor.pk:
        raise PermissionDenied(NOT_AUTHOR_ERROR)


@transaction.atomic
def update_alert(
    *,
    alert: Alert,
    actor: User,
    data: dict[str, Any],
    photo: Any = None,
) -> Alert:
    """El autor edita su alerta: todo menos el estado. Sigue publicada, sin revisión.

    Una alerta resuelta u oculta por Staff ya no se edita. Si llega una foto nueva,
    reemplaza a la anterior.
    """
    _ensure_is_author(alert, actor)
    locked = Alert.objects.select_for_update().get(pk=alert.pk)
    if not locked.is_active:
        raise Http404
    if locked.is_hidden:
        raise ValidationError({"detail": [HIDDEN_NOT_EDITABLE_ERROR]})
    if locked.status == Alert.Status.RESOLVED:
        raise ValidationError({"detail": [RESOLVED_NOT_EDITABLE_ERROR]})

    editable = {key: value for key, value in data.items() if key in EDITABLE_ALERT_FIELDS}
    cleaned = _validate_alert_fields(editable, partial=True)
    if photo is not None:
        cleaned["photo"] = _validate_photo(photo)

    for field, value in cleaned.items():
        setattr(locked, field, value)
    locked.save(update_fields=[*cleaned, "updated_at"])
    return locked


@transaction.atomic
def delete_alert(*, alert: Alert, actor: User) -> Alert:
    """El autor borra su alerta con baja lógica (también si está resuelta u oculta)."""
    _ensure_is_author(alert, actor)
    alert.deactivate()
    return alert


# -- Resolver (BK-09b) ----------------------------------------------------------------------

ALREADY_RESOLVED_ERROR = "La alerta ya está resuelta."
HIDDEN_NOT_RESOLVABLE_ERROR = "Una alerta ocultada por Staff no se puede marcar como resuelta."


def can_resolve_alert(*, alert: Alert, actor: Any) -> bool:
    """La resuelven quien la publicó, Staff o Admin."""
    if not actor or not getattr(actor, "is_authenticated", False) or not actor.is_active:
        return False
    return alert.published_by_id == actor.pk or user_has_role(actor, MODERATOR_ROLES)


@transaction.atomic
def resolve_alert(*, alert: Alert, actor: User) -> Alert:
    """Marca la alerta como resuelta y guarda quién y cuándo. Resuelta es final.

    Sale del listado por defecto y del mapa; su ficha y sus comentarios quedan.
    """
    if not can_resolve_alert(alert=alert, actor=actor):
        raise PermissionDenied(FORBIDDEN_ERROR_MESSAGE)

    # Bloquea la fila: si el autor y Staff la resuelven a la vez, el segundo recibe el error.
    locked = Alert.objects.select_for_update().get(pk=alert.pk)
    if not locked.is_active:
        raise Http404
    if locked.is_hidden:
        raise ValidationError({"detail": [HIDDEN_NOT_RESOLVABLE_ERROR]})
    if locked.status == Alert.Status.RESOLVED:
        raise ValidationError({"detail": [ALREADY_RESOLVED_ERROR]})

    locked.status = Alert.Status.RESOLVED
    locked.resolved_by = actor
    locked.resolved_at = timezone.now()
    locked.save(update_fields=["status", "resolved_by", "resolved_at", "updated_at"])

    # Si la resolvió otra persona (Staff o Admin), se le avisa al autor (BK-09d).
    if actor.pk != locked.published_by_id:
        notify_alert_resolved_by_staff(alert=locked)
    return locked


# -- Moderación de Staff (BK-09c) -------------------------------------------------------------

INVALID_HIDDEN_FILTER_ERROR = "El filtro de ocultas debe ser true o false."


def _parse_hidden_filter(raw_value: str | None) -> bool | None:
    """Convierte `?hidden=true|false` a booleano (vacío = sin filtro)."""
    if raw_value is None or raw_value == "":
        return None
    normalized = raw_value.strip().lower()
    if normalized in {"true", "false"}:
        return normalized == "true"
    raise ValidationError({"hidden": [INVALID_HIDDEN_FILTER_ERROR]})


def get_moderation_queryset(
    *,
    actor: User,
    status: str | None = None,
    situation: str | None = None,
    hidden: str | None = None,
) -> QuerySet[Alert]:
    """Cola de moderación del panel de Staff: todas las alertas no borradas.

    Incluye abiertas, resueltas, ocultas y las de usuarios desactivados, de la más reciente
    a la más antigua. El permiso se repite acá además de en la vista.
    """
    if not user_has_role(actor, MODERATOR_ROLES):
        raise PermissionDenied(FORBIDDEN_ERROR_MESSAGE)

    errors: dict[str, list[str]] = {}
    if status and status not in Alert.Status.values:
        errors["status"] = [INVALID_STATUS_FILTER_ERROR]
    if situation and situation not in Alert.Situation.values:
        errors["situation"] = [INVALID_SITUATION_FILTER_ERROR]
    try:
        is_hidden = _parse_hidden_filter(hidden)
    except ValidationError as exc:
        errors.update(exc.detail)
    if errors:
        raise ValidationError(errors)

    queryset = _with_comments_count(Alert.objects.active()).select_related(
        "published_by__role",
        "published_by__preferences",
        "resolved_by__role",
        "hidden_by__role",
    )
    if status:
        queryset = queryset.filter(status=status)
    if situation:
        queryset = queryset.filter(situation=situation)
    if is_hidden is not None:
        queryset = queryset.filter(is_hidden=is_hidden)
    return queryset.order_by("-created_at", "-id")


MAX_HIDDEN_REASON_LENGTH = Alert._meta.get_field("hidden_reason").max_length
ALREADY_HIDDEN_ERROR = "La alerta ya está oculta."
HIDDEN_REASON_TOO_LONG_ERROR = (
    f"El motivo no puede superar los {MAX_HIDDEN_REASON_LENGTH} caracteres."
)
# Genérico a propósito (como el rechazo de una mascota): no se le dan explicaciones a quien
# publica contenido malicioso.
DEFAULT_HIDDEN_REASON = (
    "Tu alerta fue ocultada porque no cumple con las pautas de Callejeros Río Cuarto."
)


@transaction.atomic
def hide_alert(*, alert: Alert, actor: User, reason: str = "") -> Alert:
    """Staff o Admin ocultan una alerta (baja lógica de moderación). Ocultar es final.

    Guarda quién, cuándo y el motivo; si no se escribe, se guarda uno genérico. La alerta
    sale del listado, del mapa y de la ficha pública; su autor la sigue viendo en
    "Mis alertas" con el motivo.
    """
    if not user_has_role(actor, MODERATOR_ROLES):
        raise PermissionDenied(FORBIDDEN_ERROR_MESSAGE)

    cleaned_reason = reason.strip() if isinstance(reason, str) else ""
    if len(cleaned_reason) > MAX_HIDDEN_REASON_LENGTH:
        raise ValidationError({"reason": [HIDDEN_REASON_TOO_LONG_ERROR]})

    # Bloquea la fila: si dos personas de Staff la ocultan a la vez, la segunda recibe el error.
    locked = Alert.objects.select_for_update().get(pk=alert.pk)
    if not locked.is_active:
        raise Http404
    if locked.is_hidden:
        raise ValidationError({"detail": [ALREADY_HIDDEN_ERROR]})

    locked.is_hidden = True
    locked.hidden_by = actor
    locked.hidden_reason = cleaned_reason or DEFAULT_HIDDEN_REASON
    locked.hidden_at = timezone.now()
    locked.save(
        update_fields=["is_hidden", "hidden_by", "hidden_reason", "hidden_at", "updated_at"]
    )
    notify_alert_hidden(alert=locked)
    return locked
