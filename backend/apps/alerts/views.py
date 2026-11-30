"""Vistas de la API de Alerta Callejeros (BK-09)."""

from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, OpenApiTypes, extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.alerts.models import Alert
from apps.alerts.serializers import (
    AlertCreateSerializer,
    AlertHideSerializer,
    AlertMapMarkerSerializer,
    AlertModerationSerializer,
    AlertSerializer,
    AlertUpdateSerializer,
    MyAlertSerializer,
    PaginatedAlertModerationSerializer,
    PaginatedAlertSerializer,
    PaginatedMyAlertSerializer,
)
from apps.alerts.services import (
    create_alert,
    delete_alert,
    get_map_alerts_queryset,
    get_moderation_queryset,
    get_my_alerts_queryset,
    get_public_alerts_queryset,
    get_visible_alert_or_404,
    hide_alert,
    resolve_alert,
    update_alert,
)
from apps.core.pagination import StandardPageNumberPagination
from apps.users.permissions import IsStaffOrAdmin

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
    """GET/PATCH/DELETE /api/alerts/{id}/ — Ficha pública; editar y borrar, solo el autor."""

    parser_classes = (MultiPartParser, FormParser, JSONParser)

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated()]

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

    @extend_schema(
        operation_id="alerts_partial_update",
        tags=[ALERTS_TAG],
        summary="Editar mi alerta",
        description=(
            "El autor edita los datos de su alerta (todos son opcionales: cambia solo lo que "
            "llega). No se puede cambiar el estado: para eso está `resolve`. Sigue publicada, "
            "sin revisión. Si llega `photo`, reemplaza a la anterior (JPG, PNG o WEBP de hasta "
            "5 MB). Las coordenadas se vuelven a redondear a nivel cuadra. Una alerta resuelta "
            "u oculta por Staff no se edita (`400`). Acepta `multipart/form-data` o JSON (sin "
            "foto). Permiso: solo el autor."
        ),
        request={
            "multipart/form-data": AlertUpdateSerializer,
            "application/json": AlertUpdateSerializer,
        },
        responses={
            200: MyAlertSerializer,
            400: OpenApiResponse(
                description="Datos inválidos, o la alerta está resuelta u oculta."
            ),
            401: OpenApiResponse(description="Sin token Bearer válido o cuenta inactiva."),
            403: OpenApiResponse(description="No es quien publicó la alerta."),
            404: OpenApiResponse(description="Alerta inexistente, borrada u oculta."),
        },
    )
    def patch(self, request: Request, alert_id: int) -> Response:
        alert = get_visible_alert_or_404(alert_id=alert_id, viewer=request.user)
        serializer = AlertUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        validated = dict(serializer.validated_data)
        photo = validated.pop("photo", None)
        alert = update_alert(alert=alert, actor=request.user, data=validated, photo=photo)
        return Response(MyAlertSerializer(alert, context={"request": request}).data)

    @extend_schema(
        operation_id="alerts_destroy",
        tags=[ALERTS_TAG],
        summary="Borrar mi alerta",
        description=(
            "El autor borra su alerta con baja lógica (`is_active=False`): sale del listado, "
            'del mapa, de la ficha y de "Mis alertas", pero la fila no se borra. Se puede '
            "borrar también una alerta resuelta u oculta. Permiso: solo el autor."
        ),
        responses={
            204: OpenApiResponse(description="Alerta borrada (baja lógica)."),
            401: OpenApiResponse(description="Sin token Bearer válido o cuenta inactiva."),
            403: OpenApiResponse(description="No es quien publicó la alerta."),
            404: OpenApiResponse(description="Alerta inexistente, borrada u oculta."),
        },
    )
    def delete(self, request: Request, alert_id: int) -> Response:
        alert = get_visible_alert_or_404(alert_id=alert_id, viewer=request.user)
        delete_alert(alert=alert, actor=request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AlertResolveView(APIView):
    """POST /api/alerts/{id}/resolve/ — Marcar una alerta como resuelta."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        operation_id="alerts_resolve",
        tags=[ALERTS_TAG],
        summary="Marcar una alerta como resuelta",
        description=(
            "Pasa la alerta a `resolved` y guarda quién (`resolved_by`) y cuándo "
            "(`resolved_at`). Sale del listado por defecto y del mapa; su ficha sigue "
            "existiendo. Resuelta es final: no se reabre ni se edita. No lleva cuerpo. "
            "Una alerta ya resuelta u oculta por Staff responde `400`. "
            "Permiso: quien la publicó, Staff o Admin."
        ),
        request=None,
        responses={
            200: AlertSerializer,
            400: OpenApiResponse(description="La alerta ya está resuelta u oculta."),
            401: OpenApiResponse(description="Sin token Bearer válido o cuenta inactiva."),
            403: OpenApiResponse(description="No es quien la publicó, ni Staff ni Admin."),
            404: OpenApiResponse(description="Alerta inexistente, borrada u oculta."),
        },
    )
    def post(self, request: Request, alert_id: int) -> Response:
        alert = get_visible_alert_or_404(alert_id=alert_id, viewer=request.user)
        alert = resolve_alert(alert=alert, actor=request.user)
        return Response(AlertSerializer(alert, context={"request": request}).data)


class AlertModerationQueueView(APIView):
    """GET /api/alerts/moderation/ — Cola de moderación de alertas del panel de Staff."""

    permission_classes = (IsStaffOrAdmin,)

    @extend_schema(
        operation_id="alerts_moderation_list",
        tags=[ALERTS_TAG],
        summary="Cola de moderación de alertas",
        description=(
            "Pestaña de alertas del panel de Staff: devuelve paginadas de a 12 (`count`, "
            "`next`, `previous`, `results`) todas las alertas no borradas, de la más reciente a "
            "la más antigua: abiertas, resueltas, ocultas y las de usuarios desactivados "
            "(`author_is_active`). Suma quién la resolvió y la moderación (`is_hidden`, "
            "`hidden_by`, `hidden_reason`, `hidden_at`). Filtros opcionales `status`, "
            "`situation` y `hidden`. Permiso: Staff o Admin (`IsStaffOrAdmin`)."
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
            OpenApiParameter(
                name="situation",
                type=OpenApiTypes.STR,
                enum=Alert.Situation.values,
                description="Opcional: `lost`, `sighted` o `emergency`.",
            ),
            OpenApiParameter(
                name="hidden",
                type=OpenApiTypes.BOOL,
                description="Opcional: `true` (solo ocultas) o `false` (solo visibles).",
            ),
        ],
        responses={
            200: PaginatedAlertModerationSerializer,
            400: OpenApiResponse(description="Filtro inválido."),
            401: OpenApiResponse(description="Sin token Bearer válido o cuenta inactiva."),
            403: OpenApiResponse(description="No es Staff ni Admin."),
        },
    )
    def get(self, request: Request) -> Response:
        alerts = get_moderation_queryset(
            actor=request.user,
            status=request.query_params.get("status"),
            situation=request.query_params.get("situation"),
            hidden=request.query_params.get("hidden"),
        )
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(alerts, request, view=self)
        serializer = AlertModerationSerializer(page, many=True, context={"request": request})
        return paginator.get_paginated_response(serializer.data)


class AlertHideView(APIView):
    """POST /api/alerts/{id}/hide/ — Staff o Admin ocultan una alerta con motivo."""

    permission_classes = (IsStaffOrAdmin,)

    @extend_schema(
        operation_id="alerts_hide",
        tags=[ALERTS_TAG],
        summary="Ocultar una alerta (moderación)",
        description=(
            "Oculta una alerta (`is_hidden=True`) y guarda quién (`hidden_by`), cuándo "
            "(`hidden_at`) y el motivo (`hidden_reason`). `reason` es opcional: si llega vacío "
            "se guarda un motivo genérico. Sale del listado, del mapa y de la ficha pública; el "
            'autor la sigue viendo en "Mis alertas" con el motivo. Ocultar es final; se puede '
            "ocultar también una alerta resuelta. Una ya oculta responde `400`. "
            "Permiso: Staff o Admin (`IsStaffOrAdmin`)."
        ),
        request=AlertHideSerializer,
        responses={
            200: AlertModerationSerializer,
            400: OpenApiResponse(description="La alerta ya está oculta o el motivo es muy largo."),
            401: OpenApiResponse(description="Sin token Bearer válido o cuenta inactiva."),
            403: OpenApiResponse(description="No es Staff ni Admin."),
            404: OpenApiResponse(description="Alerta inexistente o borrada."),
        },
    )
    def post(self, request: Request, alert_id: int) -> Response:
        alert = get_visible_alert_or_404(alert_id=alert_id, viewer=request.user)
        serializer = AlertHideSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        alert = hide_alert(
            alert=alert,
            actor=request.user,
            reason=serializer.validated_data["reason"],
        )
        return Response(AlertModerationSerializer(alert, context={"request": request}).data)
