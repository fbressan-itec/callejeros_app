"""Vistas de la API de Alerta Callejeros (BK-09)."""

from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, OpenApiTypes, extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.alerts.models import Alert
from apps.alerts.serializers import (
    AlertCreateSerializer,
    AlertMapMarkerSerializer,
    AlertSerializer,
    MyAlertSerializer,
    PaginatedAlertSerializer,
    PaginatedMyAlertSerializer,
)
from apps.alerts.services import (
    create_alert,
    get_map_alerts_queryset,
    get_my_alerts_queryset,
    get_public_alerts_queryset,
    get_visible_alert_or_404,
)
from apps.core.pagination import StandardPageNumberPagination

ALERTS_TAG = "Alertas"


class AlertListCreateView(APIView):
    """GET/POST /api/alerts/ — Listado público de alertas y publicación (con cuenta)."""

    parser_classes = (MultiPartParser, FormParser)

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated()]

    @extend_schema(
        operation_id="alerts_list",
        tags=[ALERTS_TAG],
        summary="Listar alertas",
        description=(
            "Devuelve paginadas de a 12 (`count`, `next`, `previous`, `results`) las alertas, "
            "de la más reciente a la más antigua. Por defecto solo las abiertas (`open`); con "
            "`status=resolved`, solo las resueltas (no se mezclan). No incluye las borradas, "
            "las ocultas por Staff ni las de usuarios desactivados. `contact_phone` es `null` "
            "si el autor no quiere mostrar su teléfono. Permiso: público (`AllowAny`)."
        ),
        parameters=[
            OpenApiParameter(
                name="page",
                type=OpenApiTypes.INT,
                description="Número de página (12 resultados por página).",
            ),
            OpenApiParameter(
                name="situation",
                type=OpenApiTypes.STR,
                enum=Alert.Situation.values,
                description="Filtra por situación (`lost`, `sighted` o `emergency`).",
            ),
            OpenApiParameter(
                name="status",
                type=OpenApiTypes.STR,
                enum=Alert.Status.values,
                description="`open` (por defecto) o `resolved`.",
            ),
        ],
        responses={
            200: PaginatedAlertSerializer,
            400: OpenApiResponse(description="Filtro de situación o de estado inválido."),
        },
    )
    def get(self, request: Request) -> Response:
        alerts = get_public_alerts_queryset(
            situation=request.query_params.get("situation"),
            status=request.query_params.get("status"),
        )
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(alerts, request, view=self)
        serializer = AlertSerializer(page, many=True, context={"request": request})
        return paginator.get_paginated_response(serializer.data)

    @extend_schema(
        operation_id="alerts_create",
        tags=[ALERTS_TAG],
        summary="Publicar una alerta",
        description=(
            "Publica al instante (sin revisión previa) una alerta de un animal en la calle. "
            "Se envía como `multipart/form-data` con la foto obligatoria (JPG, PNG o WEBP, "
            "hasta 5 MB). La latitud y la longitud se guardan redondeadas a 3 decimales "
            "(nivel cuadra) por privacidad. La alerta nace `open`. "
            "Permiso: usuario autenticado (`IsAuthenticated`)."
        ),
        request={"multipart/form-data": AlertCreateSerializer},
        responses={
            201: AlertSerializer,
            400: OpenApiResponse(description="Datos inválidos, falta la foto o no es válida."),
            401: OpenApiResponse(description="Sin token Bearer válido o cuenta inactiva."),
        },
    )
    def post(self, request: Request) -> Response:
        serializer = AlertCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        validated = dict(serializer.validated_data)
        photo = validated.pop("photo")
        alert = create_alert(actor=request.user, data=validated, photo=photo)

        return Response(
            AlertSerializer(alert, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class AlertMapView(APIView):
    """GET /api/alerts/map/ — Marcadores del mapa (solo alertas abiertas, sin paginar)."""

    permission_classes = (AllowAny,)

    @extend_schema(
        operation_id="alerts_map",
        tags=[ALERTS_TAG],
        summary="Marcadores del mapa de alertas",
        description=(
            "Devuelve todas las alertas abiertas, sin paginar, con los datos mínimos de cada "
            "marcador (`id`, `title`, `situation`, `latitude`, `longitude`). Una alerta "
            "resuelta, oculta o borrada no aparece en el mapa. Permiso: público (`AllowAny`)."
        ),
        responses={200: AlertMapMarkerSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        markers = AlertMapMarkerSerializer(get_map_alerts_queryset(), many=True)
        return Response(markers.data)


class MyAlertListView(APIView):
    """GET /api/alerts/mine/ — "Mis alertas" del usuario autenticado."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        operation_id="alerts_mine_list",
        tags=[ALERTS_TAG],
        summary="Listar mis alertas",
        description=(
            "Devuelve paginadas de a 12 (`count`, `next`, `previous`, `results`) las alertas "
            "que publicó el usuario autenticado y no borró, de la más reciente a la más "
            "antigua: abiertas, resueltas y ocultas por Staff (con `is_hidden` y "
            "`hidden_reason`, el motivo que escribió Staff). Filtro opcional `status`. "
            "Permiso: usuario autenticado (`IsAuthenticated`)."
        ),
        parameters=[
            OpenApiParameter(
                name="page",
                type=OpenApiTypes.INT,
                description="Número de página (12 resultados por página).",
            ),
            OpenApiParameter(
                name="status",
                type=OpenApiTypes.STR,
                enum=Alert.Status.values,
                description="Opcional: `open` o `resolved`.",
            ),
        ],
        responses={
            200: PaginatedMyAlertSerializer,
            400: OpenApiResponse(description="Filtro de estado inválido."),
            401: OpenApiResponse(description="Sin token Bearer válido o cuenta inactiva."),
        },
    )
    def get(self, request: Request) -> Response:
        alerts = get_my_alerts_queryset(
            actor=request.user,
            status=request.query_params.get("status"),
        )
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(alerts, request, view=self)
        serializer = MyAlertSerializer(page, many=True, context={"request": request})
        return paginator.get_paginated_response(serializer.data)


class AlertDetailView(APIView):
    """GET /api/alerts/{id}/ — Ficha pública de una alerta."""

    permission_classes = (AllowAny,)

    @extend_schema(
        operation_id="alerts_retrieve",
        tags=[ALERTS_TAG],
        summary="Ver la ficha de una alerta",
        description=(
            "Devuelve la ficha de una alerta abierta o resuelta. Una alerta borrada no existe "
            "para nadie; una oculta por Staff o de un usuario desactivado solo la ven su autor, "
            "Staff y Admin. `contact_phone` es `null` si el autor no quiere mostrar su "
            "teléfono. Permiso: público (`AllowAny`)."
        ),
        responses={
            200: AlertSerializer,
            404: OpenApiResponse(description="Alerta inexistente, borrada u oculta."),
        },
    )
    def get(self, request: Request, alert_id: int) -> Response:
        alert = get_visible_alert_or_404(alert_id=alert_id, viewer=request.user)
        return Response(AlertSerializer(alert, context={"request": request}).data)
