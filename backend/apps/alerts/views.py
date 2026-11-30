"""Vistas de la API de Alerta Callejeros (BK-09)."""

from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.alerts.serializers import AlertCreateSerializer, AlertSerializer
from apps.alerts.services import create_alert

ALERTS_TAG = "Alertas"


class AlertListCreateView(APIView):
    """POST /api/alerts/ — Publicar una alerta (exige cuenta)."""

    parser_classes = (MultiPartParser, FormParser)
    permission_classes = (IsAuthenticated,)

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
