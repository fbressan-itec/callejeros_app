"""Modelo de Alerta Callejeros según el diseño de DB-01 (`docs/base-de-datos.md`)."""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.models import BaseModel
from apps.core.validators import validate_image_file

# Las coordenadas se guardan con 3 decimales (unos 100 m): nivel cuadra, por privacidad.
COORDINATE_DECIMAL_PLACES = 3


class Alert(BaseModel):
    """Alerta de un animal en la calle.

    Se publica al instante (sin revisión previa) y Staff la modera después con
    `is_hidden`. Hay dos bajas lógicas distintas: `is_active = False` la borró su autor;
    `is_hidden = True` la ocultó Staff, con motivo.
    """

    class Situation(models.TextChoices):
        LOST = "lost", "Perdido"
        SIGHTED = "sighted", "Avistado"
        EMERGENCY = "emergency", "Emergencia"

    class Species(models.TextChoices):
        DOG = "dog", "Perro"
        CAT = "cat", "Gato"
        OTHER = "other", "Otro animal"

    class Status(models.TextChoices):
        OPEN = "open", "Abierta"
        RESOLVED = "resolved", "Resuelta"

    title = models.CharField("título", max_length=100)
    situation = models.CharField("situación", max_length=20, choices=Situation.choices)
    species = models.CharField("especie", max_length=10, choices=Species.choices)
    location_text = models.CharField("ubicación", max_length=150)
    latitude = models.DecimalField(
        "latitud",
        max_digits=6,
        decimal_places=COORDINATE_DECIMAL_PLACES,
        validators=[MinValueValidator(Decimal("-90")), MaxValueValidator(Decimal("90"))],
    )
    longitude = models.DecimalField(
        "longitud",
        max_digits=6,
        decimal_places=COORDINATE_DECIMAL_PLACES,
        validators=[MinValueValidator(Decimal("-180")), MaxValueValidator(Decimal("180"))],
    )
    description = models.CharField("descripción", max_length=500)
    contact_phone = models.CharField("teléfono de contacto", max_length=30)
    photo = models.ImageField(
        "foto",
        upload_to="alerts/photos/",
        validators=[validate_image_file],
    )
    status = models.CharField(
        "estado",
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
    )
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="alerts",
        verbose_name="publicada por",
    )
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="resolved_alerts",
        verbose_name="resuelta por",
        null=True,
        blank=True,
    )
    resolved_at = models.DateTimeField("resuelta el", null=True, blank=True)
    is_hidden = models.BooleanField("oculta por Staff", default=False)
    hidden_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="hidden_alerts",
        verbose_name="ocultada por",
        null=True,
        blank=True,
    )
    hidden_reason = models.CharField("motivo de ocultamiento", max_length=255, blank=True)
    hidden_at = models.DateTimeField("ocultada el", null=True, blank=True)

    class Meta:
        verbose_name = "alerta"
        verbose_name_plural = "alertas"
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(
                fields=["status", "situation", "created_at"],
                name="alert_list_filter_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.get_situation_display()} - {self.get_status_display()})"
