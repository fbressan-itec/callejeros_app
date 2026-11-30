"""Rutas de la API de alertas (`/api/alerts/`)."""

from django.urls import path

from apps.alerts.views import AlertListCreateView

app_name = "alerts"

urlpatterns = [
    path("", AlertListCreateView.as_view(), name="alert-list-create"),
]
