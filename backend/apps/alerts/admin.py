"""Configuración del panel de administración de Django para `apps.alerts`."""

from django.contrib import admin

from apps.alerts.models import Alert
from apps.core.admin import SoftDeleteAdminMixin


@admin.register(Alert)
class AlertAdmin(SoftDeleteAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "situation",
        "species",
        "status",
        "is_hidden",
        "published_by",
        "is_active",
        "created_at",
    )
    list_filter = ("status", "situation", "species", "is_hidden", "is_active")
    search_fields = ("title", "location_text", "description", "published_by__email")
    # Resolver y ocultar pasan por servicios (BK-09b y BK-09c) para guardar quién y cuándo.
    readonly_fields = (
        "status",
        "resolved_by",
        "resolved_at",
        "is_hidden",
        "hidden_by",
        "hidden_reason",
        "hidden_at",
        "created_at",
        "updated_at",
    )
