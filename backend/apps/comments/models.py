"""Modelo de comentarios según el diseño de DB-01 (`docs/base-de-datos.md`)."""

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel


def visible_comments_filter(prefix: str = "") -> Q:
    """Comentarios que se muestran: no borrados, no ocultos y de usuarios activos.

    `prefix` permite usarlo desde otra tabla (por ejemplo, `comments__` desde `Alert`).
    """
    return Q(
        **{
            f"{prefix}is_active": True,
            f"{prefix}is_hidden": False,
            f"{prefix}author__is_active": True,
        }
    )


class Comment(BaseModel):
    """Comentario de una alerta o de una noticia (exactamente una).

    Se publica al instante y Staff lo modera después. Hay dos bajas lógicas distintas:
    `is_active = False` lo borró su autor; `is_hidden = True` lo ocultó Staff, con motivo.
    """

    alert = models.ForeignKey(
        "alerts.Alert",
        on_delete=models.PROTECT,
        related_name="comments",
        verbose_name="alerta",
        null=True,
        blank=True,
        # El índice compuesto de abajo ya empieza por esta columna.
        db_index=False,
    )
    news = models.ForeignKey(
        "news.News",
        on_delete=models.PROTECT,
        related_name="comments",
        verbose_name="noticia",
        null=True,
        blank=True,
        db_index=False,
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="comments",
        verbose_name="autor",
    )
    text = models.CharField("texto", max_length=500)
    is_hidden = models.BooleanField("oculto por Staff", default=False)
    hidden_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="hidden_comments",
        verbose_name="ocultado por",
        null=True,
        blank=True,
    )
    hidden_reason = models.CharField("motivo de ocultamiento", max_length=255, blank=True)
    hidden_at = models.DateTimeField("ocultado el", null=True, blank=True)

    class Meta:
        verbose_name = "comentario"
        verbose_name_plural = "comentarios"
        ordering = ["created_at", "id"]
        indexes = [
            models.Index(fields=["alert", "created_at"], name="comment_alert_created_idx"),
            models.Index(fields=["news", "created_at"], name="comment_news_created_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(alert__isnull=False, news__isnull=True)
                    | Q(alert__isnull=True, news__isnull=False)
                ),
                name="comment_exactly_one_target",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.author.email}: {self.text[:50]}"
