import type {
  AlertItem,
  AlertMapMarker,
  AlertSituation,
  AlertStatus,
} from "@/lib/alerts/types";
import { api } from "@/lib/api/client";
import type { PaginatedResponse } from "@/lib/api/pagination";
import { requestWithAuth } from "@/lib/auth/session";

export interface FetchAlertOptions {
  signal?: AbortSignal;
}

export interface AlertListParams {
  situation?: AlertSituation;
  /** Sin estado, la API trae solo las abiertas. */
  status?: AlertStatus;
  page?: number;
}

/**
 * Pide una página de `GET /api/alerts/` (de a 12, de la más reciente a la más antigua).
 * Si hay sesión manda el token: el autor, Staff y Admin ven el teléfono aunque esté oculto.
 */
export function fetchAlerts(
  params: AlertListParams = {},
  options: FetchAlertOptions = {},
): Promise<PaginatedResponse<AlertItem>> {
  const query = new URLSearchParams();
  if (params.situation) query.set("situation", params.situation);
  if (params.status) query.set("status", params.status);
  if (params.page && params.page > 1) query.set("page", String(params.page));
  const search = query.toString();
  return requestWithAuth(
    (headers) =>
      api.get<PaginatedResponse<AlertItem>>(
        search ? `alerts/?${search}` : "alerts/",
        { headers, signal: options.signal },
      ),
    { allowPublicFallback: true },
  );
}

/** Ficha de una alerta abierta o resuelta (`GET /api/alerts/{id}/`). */
export function fetchAlertById(
  alertId: number,
  options: FetchAlertOptions = {},
): Promise<AlertItem> {
  return requestWithAuth(
    (headers) =>
      api.get<AlertItem>(`alerts/${alertId}/`, {
        headers,
        signal: options.signal,
      }),
    { allowPublicFallback: true },
  );
}

/** Marcadores del mapa, sin paginar (`GET /api/alerts/map/`, público). */
export function fetchAlertMarkers(
  options: FetchAlertOptions = {},
): Promise<AlertMapMarker[]> {
  return api.get<AlertMapMarker[]>("alerts/map/", { signal: options.signal });
}

/**
 * Marca una alerta como resuelta (`POST /api/alerts/{id}/resolve/`): la puede marcar quien la
 * publicó, Staff o Admin. Es final: no se reabre.
 */
export function resolveAlert(alertId: number): Promise<AlertItem> {
  return requestWithAuth((headers) =>
    api.post<AlertItem>(`alerts/${alertId}/resolve/`, undefined, { headers }),
  );
}

/** Publica una alerta con su foto (`POST /api/alerts/`, exige sesión). */
export function createAlert(
  formData: FormData,
  options: FetchAlertOptions = {},
): Promise<AlertItem> {
  return requestWithAuth((headers) =>
    api.post<AlertItem>("alerts/", formData, {
      headers,
      signal: options.signal,
    }),
  );
}
