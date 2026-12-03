"""Vistas de la API de comentarios de alertas y noticias (BK-10)."""

from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, OpenApiTypes, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.alerts.models import Alert
from apps.comments.serializers import (
    CommentHideSerializer,
    CommentModerationSerializer,
    CommentSerializer,
    CommentWriteSerializer,
    PaginatedCommentModerationSerializer,
    PaginatedCommentSerializer,
)
from apps.comments.services import (
    TARGET_FILTERS,
    create_comment,
    delete_comment,
    get_alert_for_comments_or_404,
    get_moderation_queryset,
    get_news_for_comments_or_404,
    get_visible_comment_or_404,
    get_visible_comments_queryset,
    hide_comment,
    update_comment,
)
from apps.core.pagination import StandardPageNumberPagination
from apps.news.models import News
from apps.users.permissions import IsStaffOrAdmin

COMMENTS_TAG = "Comentarios"

PAGE_PARAMETER = OpenApiParameter(
    name="page",
    type=OpenApiTypes.INT,
    description="Número de página (12 resultados por página).",
)
UNAUTHORIZED_RESPONSE = OpenApiResponse(description="Sin token Bearer válido o cuenta inactiva.")
ALERT_NOT_FOUND_RESPONSE = OpenApiResponse(
    description="Alerta inexistente, borrada o que no podés ver."
)
NEWS_NOT_FOUND_RESPONSE = OpenApiResponse(
    description="Noticia inexistente, dada de baja o de un usuario desactivado."
)
COMMENT_NOT_FOUND_RESPONSE = OpenApiResponse(
    description="Comentario inexistente, borrado, oculto o que no podés ver."
)
NOT_MODERATOR_RESPONSE = OpenApiResponse(description="No es Staff ni Admin.")


class BaseCommentListCreateView(APIView):
    """Leer (público) y escribir (con cuenta) los comentarios de una alerta o una noticia."""

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated()]

    def list_comments(self, request: Request, **target: Alert | News) -> Response:
        paginator = StandardPageNumberPagination()
        comments = get_visible_comments_queryset(**target)
        page = paginator.paginate_queryset(comments, request, view=self)
        return paginator.get_paginated_response(CommentSerializer(page, many=True).data)

    def publish_comment(self, request: Request, **target: Alert | News) -> Response:
        serializer = CommentWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = create_comment(
            actor=request.user,
            text=serializer.validated_data["text"],
            **target,
        )
        return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)


class AlertCommentListCreateView(BaseCommentListCreateView):
    """GET/POST /api/alerts/{id}/comments/ — Comentarios de una alerta."""

    @extend_schema(
        operation_id="alert_comments_list",
        tags=[COMMENTS_TAG],
        summary="Leer los comentarios de una alerta",
        description=(
            "Devuelve paginados de a 12 (`count`, `next`, `previous`, `results`) los "
            "comentarios, del más viejo al más nuevo. No incluye los borrados, los ocultos ni "
            "los de usuarios desactivados. Si la alerta está oculta o su autor está "
            "desactivado, solo los leen Staff y Admin. Permiso: público (`AllowAny`)."
        ),
        parameters=[PAGE_PARAMETER],
        responses={200: PaginatedCommentSerializer, 404: ALERT_NOT_FOUND_RESPONSE},
    )
    def get(self, request: Request, alert_id: int) -> Response:
        alert = get_alert_for_comments_or_404(alert_id=alert_id, viewer=request.user)
        return self.list_comments(request, alert=alert)

    @extend_schema(
        operation_id="alert_comments_create",
        tags=[COMMENTS_TAG],
        summary="Comentar en una alerta",
        description=(
            "Publica el comentario al instante, sin revisión previa, y avisa a quien publicó la "
            "alerta. Una alerta resuelta, "
            "oculta o de un usuario desactivado no recibe comentarios. "
            "Permiso: usuario autenticado (`IsAuthenticated`)."
        ),
        request=CommentWriteSerializer,
        responses={
            201: CommentSerializer,
            400: OpenApiResponse(
                description="Texto vacío o muy largo, o la alerta no recibe comentarios."
            ),
            401: UNAUTHORIZED_RESPONSE,
            404: ALERT_NOT_FOUND_RESPONSE,
        },
    )
    def post(self, request: Request, alert_id: int) -> Response:
        alert = get_alert_for_comments_or_404(alert_id=alert_id, viewer=request.user)
        return self.publish_comment(request, alert=alert)


class NewsCommentListCreateView(BaseCommentListCreateView):
    """GET/POST /api/news/{id}/comments/ — Comentarios de una noticia."""

    @extend_schema(
        operation_id="news_comments_list",
        tags=[COMMENTS_TAG],
        summary="Leer los comentarios de una noticia",
        description=(
            "Devuelve paginados de a 12 (`count`, `next`, `previous`, `results`) los "
            "comentarios, del más viejo al más nuevo. No incluye los borrados, los ocultos ni "
            "los de usuarios desactivados. Permiso: público (`AllowAny`)."
        ),
        parameters=[PAGE_PARAMETER],
        responses={200: PaginatedCommentSerializer, 404: NEWS_NOT_FOUND_RESPONSE},
    )
    def get(self, request: Request, news_id: int) -> Response:
        return self.list_comments(request, news=get_news_for_comments_or_404(news_id=news_id))

    @extend_schema(
        operation_id="news_comments_create",
        tags=[COMMENTS_TAG],
        summary="Comentar en una noticia",
        description=(
            "Publica el comentario al instante, sin revisión previa. "
            "Permiso: usuario autenticado (`IsAuthenticated`)."
        ),
        request=CommentWriteSerializer,
        responses={
            201: CommentSerializer,
            400: OpenApiResponse(description="Texto vacío o muy largo."),
            401: UNAUTHORIZED_RESPONSE,
            404: NEWS_NOT_FOUND_RESPONSE,
        },
    )
    def post(self, request: Request, news_id: int) -> Response:
        return self.publish_comment(request, news=get_news_for_comments_or_404(news_id=news_id))


class CommentDetailView(APIView):
    """PATCH/DELETE /api/comments/{id}/ — El autor edita o borra su comentario."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        operation_id="comments_partial_update",
        tags=[COMMENTS_TAG],
        summary="Editar mi comentario",
        description=(
            "Cambia el texto, sin límite de tiempo. En una alerta resuelta, oculta o de un "
            "usuario desactivado no se edita. Permiso: solo el autor."
        ),
        request=CommentWriteSerializer,
        responses={
            200: CommentSerializer,
            400: OpenApiResponse(
                description="Texto vacío o muy largo, o la alerta no admite cambios."
            ),
            401: UNAUTHORIZED_RESPONSE,
            403: OpenApiResponse(description="No es quien escribió el comentario."),
            404: COMMENT_NOT_FOUND_RESPONSE,
        },
    )
    def patch(self, request: Request, comment_id: int) -> Response:
        comment = get_visible_comment_or_404(comment_id=comment_id, viewer=request.user)
        serializer = CommentWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = update_comment(
            comment=comment,
            actor=request.user,
            text=serializer.validated_data["text"],
        )
        return Response(CommentSerializer(comment).data)

    @extend_schema(
        operation_id="comments_destroy",
        tags=[COMMENTS_TAG],
        summary="Borrar mi comentario",
        description=(
            "Baja lógica (`is_active=False`): deja de verse, pero la fila no se borra. También "
            "se puede en una alerta resuelta. Permiso: solo el autor."
        ),
        responses={
            204: OpenApiResponse(description="Comentario borrado."),
            401: UNAUTHORIZED_RESPONSE,
            403: OpenApiResponse(description="No es quien escribió el comentario."),
            404: COMMENT_NOT_FOUND_RESPONSE,
        },
    )
    def delete(self, request: Request, comment_id: int) -> Response:
        comment = get_visible_comment_or_404(comment_id=comment_id, viewer=request.user)
        delete_comment(comment=comment, actor=request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CommentModerationListView(APIView):
    """GET /api/comments/moderation/ — Pestaña de comentarios del panel de Staff."""

    permission_classes = (IsStaffOrAdmin,)

    @extend_schema(
        operation_id="comments_moderation_list",
        tags=[COMMENTS_TAG],
        summary="Lista de moderación de comentarios",
        description=(
            "Devuelve paginados de a 12 (`count`, `next`, `previous`, `results`) los "
            "comentarios de alertas y noticias, del más nuevo al más viejo, también los ocultos "
            "y los de usuarios desactivados. No incluye los borrados ni los de alertas borradas "
            "o noticias dadas de baja. Permiso: Staff o Admin (`IsStaffOrAdmin`)."
        ),
        parameters=[
            PAGE_PARAMETER,
            OpenApiParameter(
                name="hidden",
                type=OpenApiTypes.BOOL,
                description="Opcional: `true` (solo ocultos) o `false` (solo visibles).",
            ),
            OpenApiParameter(
                name="target",
                type=OpenApiTypes.STR,
                enum=list(TARGET_FILTERS),
                description="Opcional: solo los de alertas (`alert`) o de noticias (`news`).",
            ),
        ],
        responses={
            200: PaginatedCommentModerationSerializer,
            400: OpenApiResponse(description="Filtro inválido."),
            401: UNAUTHORIZED_RESPONSE,
            403: NOT_MODERATOR_RESPONSE,
        },
    )
    def get(self, request: Request) -> Response:
        comments = get_moderation_queryset(
            actor=request.user,
            hidden=request.query_params.get("hidden"),
            target=request.query_params.get("target"),
        )
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(comments, request, view=self)
        return paginator.get_paginated_response(CommentModerationSerializer(page, many=True).data)


class CommentHideView(APIView):
    """POST /api/comments/{id}/hide/ — Staff o Admin ocultan un comentario con motivo."""

    permission_classes = (IsStaffOrAdmin,)

    @extend_schema(
        operation_id="comments_hide",
        tags=[COMMENTS_TAG],
        summary="Ocultar un comentario (moderación)",
        description=(
            "Oculta un comentario, guarda quién, cuándo y el motivo, y avisa a su autor. "
            "`reason` es opcional: si "
            "llega vacío se guarda un motivo genérico. Ocultar es final. "
            "Permiso: Staff o Admin (`IsStaffOrAdmin`)."
        ),
        request=CommentHideSerializer,
        responses={
            200: CommentModerationSerializer,
            400: OpenApiResponse(description="Ya está oculto o el motivo es muy largo."),
            401: UNAUTHORIZED_RESPONSE,
            403: NOT_MODERATOR_RESPONSE,
            404: OpenApiResponse(
                description="Comentario inexistente, borrado, o de una alerta o noticia borrada."
            ),
        },
    )
    def post(self, request: Request, comment_id: int) -> Response:
        serializer = CommentHideSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = hide_comment(
            comment_id=comment_id,
            actor=request.user,
            reason=serializer.validated_data["reason"],
        )
        return Response(CommentModerationSerializer(comment).data)
