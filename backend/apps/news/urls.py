"""Rutas de la API de noticias (`/api/news/`)."""

from django.urls import path

from apps.news.views import NewsDetailView, NewsListCreateView

app_name = "news"

urlpatterns = [
    path("", NewsListCreateView.as_view(), name="news-list-create"),
    path("<int:news_id>/", NewsDetailView.as_view(), name="news-detail"),
]
