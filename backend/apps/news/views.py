"""Vistas de la API de noticias y eventos (BK-13)."""

from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, OpenApiTypes, extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.pagination import StandardPageNumberPagination
from apps.news.serializers import (
    NewsCreateSerializer,
    NewsSerializer,
    NewsUpdateSerializer,
    PaginatedNewsSerializer,
)
from apps.news.services import (
    create_news,
    delete_news,
    get_public_news_or_404,
    get_public_news_queryset,
    update_news,
)
from apps.users.permissions import IsShelterStaffOrAdmin

NEWS_TAG = "Noticias"


class NewsListCreateView(APIView):
    """GET/POST /api/news/ — Listado público y publicación de noticias."""

    parser_classes = (MultiPartParser, FormParser)

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsShelterStaffOrAdmin()]

    @extend_schema(
        operation_id="news_list",
        tags=[NEWS_TAG],
        summary="Listar noticias",
        description=(
            "Devuelve paginadas de a 12 (`count`, `next`, `previous`, `results`) las noticias, "
            "de la más nueva a la más antigua. No incluye las dadas de baja ni las de usuarios "
            "desactivados. Permiso: público (`AllowAny`)."
        ),
        parameters=[
            OpenApiParameter(
                name="page",
                type=OpenApiTypes.INT,
                description="Número de página (12 resultados por página).",
            ),
        ],
        responses={200: PaginatedNewsSerializer},
    )
    def get(self, request: Request) -> Response:
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(get_public_news_queryset(), request, view=self)
        serializer = NewsSerializer(page, many=True, context={"request": request})
        return paginator.get_paginated_response(serializer.data)

    @extend_schema(
        operation_id="news_create",
        tags=[NEWS_TAG],
        summary="Publicar una noticia",
        description=(
            "Publica una noticia al instante (sin borradores ni revisión) y avisa a los usuarios "
            "que quieren recibir noticias. Se envía como "
            "`multipart/form-data` con la foto obligatoria (JPG, PNG o WEBP, hasta 5 MB). "
            "`place` es opcional. "
            "Permiso: Refugio verificado, Staff o Admin (`IsShelterStaffOrAdmin`)."
        ),
        request={"multipart/form-data": NewsCreateSerializer},
        responses={
            201: NewsSerializer,
            400: OpenApiResponse(description="Datos inválidos, falta la foto o no es válida."),
            401: OpenApiResponse(description="Sin token Bearer válido o cuenta inactiva."),
            403: OpenApiResponse(description="El rol no puede publicar noticias."),
        },
    )
    def post(self, request: Request) -> Response:
        serializer = NewsCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        validated = dict(serializer.validated_data)
        photo = validated.pop("photo")
        news = create_news(actor=request.user, data=validated, photo=photo)

        return Response(
            NewsSerializer(news, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class NewsDetailView(APIView):
    """GET/PATCH/DELETE /api/news/{id}/ — Ver, editar y dar de baja una noticia."""

    parser_classes = (MultiPartParser, FormParser, JSONParser)

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsShelterStaffOrAdmin()]

    @extend_schema(
        operation_id="news_retrieve",
        tags=[NEWS_TAG],
        summary="Ver una noticia",
        description="Devuelve la noticia completa. Permiso: público (`AllowAny`).",
        responses={
            200: NewsSerializer,
            404: OpenApiResponse(
                description="Noticia inexistente, dada de baja o de un usuario desactivado."
            ),
        },
    )
    def get(self, request: Request, news_id: int) -> Response:
        news = get_public_news_or_404(news_id=news_id)
        return Response(NewsSerializer(news, context={"request": request}).data)

    @extend_schema(
        operation_id="news_partial_update",
        tags=[NEWS_TAG],
        summary="Editar una noticia",
        description=(
            "Cambia solo los campos que llegan. Si llega `photo`, reemplaza a la anterior. "
            "Acepta `multipart/form-data` o JSON (sin foto). Permiso: el autor, mientras sea "
            "Refugio verificado, Staff o Admin; Staff y Admin, todas."
        ),
        request={
            "multipart/form-data": NewsUpdateSerializer,
            "application/json": NewsUpdateSerializer,
        },
        responses={
            200: NewsSerializer,
            400: OpenApiResponse(description="Datos inválidos."),
            401: OpenApiResponse(description="Sin token Bearer válido o cuenta inactiva."),
            403: OpenApiResponse(description="No puede gestionar esta noticia."),
            404: OpenApiResponse(
                description="Noticia inexistente, dada de baja o de un usuario desactivado."
            ),
        },
    )
    def patch(self, request: Request, news_id: int) -> Response:
        news = get_public_news_or_404(news_id=news_id)
        serializer = NewsUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        validated = dict(serializer.validated_data)
        photo = validated.pop("photo", None)
        news = update_news(news=news, actor=request.user, data=validated, photo=photo)
        return Response(NewsSerializer(news, context={"request": request}).data)

    @extend_schema(
        operation_id="news_destroy",
        tags=[NEWS_TAG],
        summary="Dar de baja una noticia",
        description=(
            "Baja lógica (`is_active=False`): deja de verse, pero la fila no se borra. "
            "Permiso: el autor, mientras sea Refugio verificado, Staff o Admin; Staff y "
            "Admin, todas."
        ),
        responses={
            204: OpenApiResponse(description="Noticia dada de baja."),
            401: OpenApiResponse(description="Sin token Bearer válido o cuenta inactiva."),
            403: OpenApiResponse(description="No puede gestionar esta noticia."),
            404: OpenApiResponse(
                description="Noticia inexistente, dada de baja o de un usuario desactivado."
            ),
        },
    )
    def delete(self, request: Request, news_id: int) -> Response:
        news = get_public_news_or_404(news_id=news_id)
        delete_news(news=news, actor=request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
