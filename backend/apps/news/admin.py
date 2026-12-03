"""Configuración del panel de administración de Django para `apps.news`."""

from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest

from apps.core.admin import SoftDeleteAdminMixin
from apps.news.models import News
from apps.news.services import delete_news, reactivate_news


@admin.register(News)
class NewsAdmin(SoftDeleteAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "tag_label",
        "author",
        "is_active",
        "deactivated_by",
        "created_at",
    )
    list_filter = ("tag_color", "is_active")
    search_fields = ("title", "summary", "place", "author__email")
    # La baja y la reactivación van por las acciones, que guardan quién y cuándo.
    readonly_fields = (
        "is_active",
        "deactivated_by",
        "deactivated_at",
        "created_at",
        "updated_at",
    )

    @admin.action(description="Dar de baja seleccionados")
    def deactivate_selected(self, request: HttpRequest, queryset: QuerySet[News]) -> None:
        # Las que ya estaban dadas de baja no se tocan: conservan quién y cuándo.
        for news in queryset.filter(is_active=True):
            delete_news(news=news, actor=request.user)

    @admin.action(description="Reactivar seleccionados")
    def reactivate_selected(self, request: HttpRequest, queryset: QuerySet[News]) -> None:
        for news in queryset.filter(is_active=False):
            reactivate_news(news=news, actor=request.user)
