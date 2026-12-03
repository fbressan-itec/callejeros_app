"""Rutas de la API de comentarios (cuelgan de `/api/`)."""

from django.urls import path

from apps.comments.views import (
    AlertCommentListCreateView,
    CommentDetailView,
    CommentHideView,
    CommentModerationListView,
    NewsCommentListCreateView,
)

app_name = "comments"

urlpatterns = [
    path(
        "alerts/<int:alert_id>/comments/",
        AlertCommentListCreateView.as_view(),
        name="alert-comments",
    ),
    path(
        "news/<int:news_id>/comments/",
        NewsCommentListCreateView.as_view(),
        name="news-comments",
    ),
    path(
        "comments/moderation/",
        CommentModerationListView.as_view(),
        name="comment-moderation",
    ),
    path("comments/<int:comment_id>/", CommentDetailView.as_view(), name="comment-detail"),
    path("comments/<int:comment_id>/hide/", CommentHideView.as_view(), name="comment-hide"),
]
