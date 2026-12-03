"""Modelo de noticias y eventos según el diseño de DB-01 (`docs/base-de-datos.md`)."""

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel
from apps.core.validators import validate_image_file


class News(BaseModel):
    """Noticia o evento. Se publica al instante: no tiene borradores ni revisión previa."""

    class TagColor(models.TextChoices):
        EMERALD = "emerald", "Verde"
        BLUE = "blue", "Azul"

    title = models.CharField("título", max_length=100)
    summary = models.CharField("resumen", max_length=300)
    # Texto simple: una línea vacía separa los párrafos.
    body = models.TextField("cuerpo", max_length=5000)
    tag_label = models.CharField("etiqueta", max_length=40)
    tag_color = models.CharField("color de la etiqueta", max_length=10, choices=TagColor.choices)
    # Opcional: no toda noticia es un evento con un lugar.
    place = models.CharField("lugar", max_length=150, blank=True, default="")
    photo = models.ImageField(
        "foto",
        upload_to="news/photos/",
        validators=[validate_image_file],
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="news",
        verbose_name="autor",
    )
    # Vacíos mientras la noticia está activa.
    deactivated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="deactivated_news",
        verbose_name="dada de baja por",
        null=True,
        blank=True,
    )
    deactivated_at = models.DateTimeField("dada de baja el", null=True, blank=True)

    class Meta:
        verbose_name = "noticia"
        verbose_name_plural = "noticias"
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["created_at"], name="news_created_idx")]

    def __str__(self) -> str:
        return self.title
