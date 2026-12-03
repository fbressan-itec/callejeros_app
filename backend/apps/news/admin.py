"""Configuración del panel de administración de Django para `apps.news`."""

from django.contrib import admin

from apps.core.admin import SoftDeleteAdminMixin
from apps.news.models import News


@admin.register(News)
class NewsAdmin(SoftDeleteAdminMixin, admin.ModelAdmin):
    list_display = ("id", "title", "tag_label", "author", "is_active", "created_at")
    list_filter = ("tag_color", "is_active")
    search_fields = ("title", "summary", "place", "author__email")
    readonly_fields = ("created_at", "updated_at")
