"""Serializers de la API de Alerta Callejeros (BK-09).

Los serializers solo validan el formato; las reglas de negocio están en `services.py`.
"""

from rest_framework import serializers

from apps.alerts.models import COORDINATE_DECIMAL_PLACES, Alert
from apps.alerts.services import (
    CONTACT_PHONE_REQUIRED_ERROR,
    DESCRIPTION_REQUIRED_ERROR,
    LOCATION_REQUIRED_ERROR,
    PHOTO_REQUIRED_ERROR,
    SITUATION_INVALID_ERROR,
    SPECIES_INVALID_ERROR,
    TITLE_REQUIRED_ERROR,
    can_see_contact_phone,
    get_comments_count,
)
from apps.users.models import User
from apps.users.serializers import RoleSummarySerializer

ALERT_SITUATION_CHOICES = Alert.Situation.choices
ALERT_SPECIES_CHOICES = Alert.Species.choices
ALERT_STATUS_CHOICES = Alert.Status.choices


def _coordinate_field() -> serializers.DecimalField:
    """Coordenada de salida: número (no texto) con los 3 decimales guardados."""
    return serializers.DecimalField(
        max_digits=6,
        decimal_places=COORDINATE_DECIMAL_PLACES,
        coerce_to_string=False,
        read_only=True,
    )


class AlertPublisherSerializer(serializers.ModelSerializer):
    """Datos públicos de quien publicó la alerta, con su insignia de rol."""

    role = RoleSummarySerializer(read_only=True)

    class Meta:
        model = User
        fields = ("id", "first_name", "last_name", "role")
        read_only_fields = fields


class AlertSerializer(serializers.ModelSerializer):
    """Ficha de una alerta.

    `contact_phone` es `null` si el autor apagó "Mostrar mi teléfono en mis alertas".
    No expone los datos internos de moderación (quién la ocultó y por qué).
    """

    published_by = AlertPublisherSerializer(read_only=True)
    contact_phone = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField(
        help_text="Comentarios visibles: sin borrados, ocultos ni de usuarios desactivados."
    )
    latitude = _coordinate_field()
    longitude = _coordinate_field()

    class Meta:
        model = Alert
        fields = (
            "id",
            "title",
            "situation",
            "species",
            "location_text",
            "latitude",
            "longitude",
            "description",
            "contact_phone",
            "photo",
            "status",
            "published_by",
            "created_at",
            "resolved_at",
            "comments_count",
        )
        read_only_fields = fields

    def get_contact_phone(self, alert: Alert) -> str | None:
        request = self.context.get("request")
        viewer = getattr(request, "user", None)
        if can_see_contact_phone(alert=alert, viewer=viewer):
            return alert.contact_phone
        return None

    def get_comments_count(self, alert: Alert) -> int:
        return get_comments_count(alert)


class AlertCreateSerializer(serializers.Serializer):
    """Valida el formato de entrada para publicar una alerta (multipart con la foto)."""

    title = serializers.CharField(
        error_messages={"required": TITLE_REQUIRED_ERROR, "blank": TITLE_REQUIRED_ERROR},
    )
    situation = serializers.ChoiceField(
        choices=ALERT_SITUATION_CHOICES,
        error_messages={
            "required": SITUATION_INVALID_ERROR,
            "invalid_choice": SITUATION_INVALID_ERROR,
        },
    )
    species = serializers.ChoiceField(
        choices=ALERT_SPECIES_CHOICES,
        error_messages={
            "required": SPECIES_INVALID_ERROR,
            "invalid_choice": SPECIES_INVALID_ERROR,
        },
    )
    location_text = serializers.CharField(
        error_messages={"required": LOCATION_REQUIRED_ERROR, "blank": LOCATION_REQUIRED_ERROR},
    )
    # Llegan con todos los decimales del mapa; el servicio los redondea a nivel cuadra.
    latitude = serializers.FloatField(help_text="Latitud del punto en el mapa (-90 a 90).")
    longitude = serializers.FloatField(help_text="Longitud del punto en el mapa (-180 a 180).")
    description = serializers.CharField(
        error_messages={
            "required": DESCRIPTION_REQUIRED_ERROR,
            "blank": DESCRIPTION_REQUIRED_ERROR,
        },
    )
    contact_phone = serializers.CharField(
        error_messages={
            "required": CONTACT_PHONE_REQUIRED_ERROR,
            "blank": CONTACT_PHONE_REQUIRED_ERROR,
        },
    )
    # `FileField` y no `ImageField`: el formato y el peso los valida el servicio con
    # `validate_image_file`, así los mensajes son los mismos en toda la API.
    photo = serializers.FileField(
        help_text="Foto del animal: JPG, PNG o WEBP de hasta 5 MB.",
        error_messages={"required": PHOTO_REQUIRED_ERROR, "empty": PHOTO_REQUIRED_ERROR},
    )


class AlertUpdateSerializer(AlertCreateSerializer):
    """Mismos campos y mensajes que al publicar, pero todos opcionales (edición parcial).

    No incluye `status`: una alerta se resuelve con su propio endpoint.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.required = False


class PaginatedAlertSerializer(serializers.Serializer):
    """Respuesta paginada del listado de alertas (12 resultados por página)."""

    count = serializers.IntegerField(read_only=True)
    next = serializers.URLField(allow_null=True, read_only=True)
    previous = serializers.URLField(allow_null=True, read_only=True)
    results = AlertSerializer(many=True, read_only=True)


class AlertMapMarkerSerializer(serializers.ModelSerializer):
    """Datos mínimos de un marcador del mapa (abre la ficha con `id`)."""

    latitude = _coordinate_field()
    longitude = _coordinate_field()

    class Meta:
        model = Alert
        fields = ("id", "title", "situation", "latitude", "longitude")
        read_only_fields = fields


class MyAlertSerializer(AlertSerializer):
    """Alerta vista por su autor en "Mis alertas": suma si Staff la ocultó y por qué.

    No expone quién la ocultó: solo el motivo, como el rechazo de una mascota.
    """

    class Meta(AlertSerializer.Meta):
        fields = (*AlertSerializer.Meta.fields, "is_hidden", "hidden_reason")
        read_only_fields = fields


class PaginatedMyAlertSerializer(serializers.Serializer):
    """Respuesta paginada de "Mis alertas" (12 resultados por página)."""

    count = serializers.IntegerField(read_only=True)
    next = serializers.URLField(allow_null=True, read_only=True)
    previous = serializers.URLField(allow_null=True, read_only=True)
    results = MyAlertSerializer(many=True, read_only=True)


class AlertModerationSerializer(AlertSerializer):
    """Alerta vista desde el panel de Staff: suma la moderación y quién la resolvió.

    `author_is_active` avisa si la cuenta del autor está desactivada (su alerta no se ve en
    lo público, pero Staff la sigue viendo).
    """

    resolved_by = AlertPublisherSerializer(read_only=True)
    hidden_by = AlertPublisherSerializer(read_only=True)
    author_is_active = serializers.BooleanField(source="published_by.is_active", read_only=True)

    class Meta(AlertSerializer.Meta):
        fields = (
            *AlertSerializer.Meta.fields,
            "author_is_active",
            "resolved_by",
            "is_hidden",
            "hidden_by",
            "hidden_reason",
            "hidden_at",
        )
        read_only_fields = fields


class PaginatedAlertModerationSerializer(serializers.Serializer):
    """Respuesta paginada de la cola de moderación (12 resultados por página)."""

    count = serializers.IntegerField(read_only=True)
    next = serializers.URLField(allow_null=True, read_only=True)
    previous = serializers.URLField(allow_null=True, read_only=True)
    results = AlertModerationSerializer(many=True, read_only=True)


class AlertHideSerializer(serializers.Serializer):
    """Motivo opcional para ocultar una alerta (si viene vacío se guarda uno genérico)."""

    reason = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
        help_text="Motivo para el autor (opcional, hasta 255 caracteres).",
    )
