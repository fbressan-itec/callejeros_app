"""Rutas de la API de alertas (`/api/alerts/`)."""

from django.urls import path

from apps.alerts.views import (
    AlertDetailView,
    AlertHideView,
    AlertListCreateView,
    AlertMapView,
    AlertModerationQueueView,
    AlertResolveView,
    MyAlertListView,
)

app_name = "alerts"

urlpatterns = [
    path("", AlertListCreateView.as_view(), name="alert-list-create"),
    path("map/", AlertMapView.as_view(), name="alert-map"),
    path("mine/", MyAlertListView.as_view(), name="alert-mine"),
    path("moderation/", AlertModerationQueueView.as_view(), name="alert-moderation"),
    path("<int:alert_id>/", AlertDetailView.as_view(), name="alert-detail"),
    path("<int:alert_id>/resolve/", AlertResolveView.as_view(), name="alert-resolve"),
    path("<int:alert_id>/hide/", AlertHideView.as_view(), name="alert-hide"),
]
