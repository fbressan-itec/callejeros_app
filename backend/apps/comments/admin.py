"""Configuración del panel de administración de Django para `apps.comments`."""

from django.contrib import admin
from django.http import HttpRequest

from apps.comments.models import Comment
from apps.core.admin import SoftDeleteAdminMixin


@admin.register(Comment)
class CommentAdmin(SoftDeleteAdminMixin, admin.ModelAdmin):
    """Solo consulta, baja y reactivación: un comentario ajeno no se escribe ni se edita."""

    list_display = (
        "id",
        "text",
        "author",
        "alert",
        "news",
        "is_hidden",
        "is_active",
        "created_at",
    )
    list_filter = ("is_hidden", "is_active")
    list_select_related = ("author", "alert", "news")
    search_fields = ("text", "author__email")
    readonly_fields = (
        "alert",
        "news",
        "author",
        "text",
        "is_hidden",
        "hidden_by",
        "hidden_reason",
        "hidden_at",
        "is_active",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False
