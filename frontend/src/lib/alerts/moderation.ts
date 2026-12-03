import { z } from "zod";

import type { AlertModerationItem } from "@/lib/alerts/types";
import { api } from "@/lib/api/client";
import type { PaginatedResponse } from "@/lib/api/pagination";
import { requestWithAuth } from "@/lib/auth/session";

/**
 * Moderación de alertas en el panel de Staff (`producto/03-reglas-de-negocio.md`, "Alertas").
 * El motivo por defecto y su largo son los del back (`backend/apps/alerts/services.py`).
 */

export const MAX_HIDDEN_REASON_LENGTH = 255;

/** Motivo que guarda el back si se oculta sin escribir uno. */
export const DEFAULT_HIDDEN_REASON =
  "Tu alerta fue ocultada porque no cumple con las pautas de Callejeros Río Cuarto.";

export const hideAlertSchema = z.object({
  reason: z
    .string()
    .trim()
    .max(
      MAX_HIDDEN_REASON_LENGTH,
      `El motivo no puede superar los ${MAX_HIDDEN_REASON_LENGTH} caracteres.`,
    ),
});

export type HideAlertValues = z.infer<typeof hideAlertSchema>;

export type AlertModerationFilter = "open" | "resolved" | "hidden";

/**
 * Filtros de la pestaña. Abiertas y Resueltas no incluyen las ocultas: esas van aparte, sean
 * abiertas o resueltas.
 */
export const ALERT_MODERATION_FILTERS: Record<
  AlertModerationFilter,
  { label: string; query: Record<string, string> }
> = {
  open: { label: "🚨 Abiertas", query: { status: "open", hidden: "false" } },
  resolved: {
    label: "✅ Resueltas",
    query: { status: "resolved", hidden: "false" },
  },
  hidden: { label: "🚫 Ocultas", query: { hidden: "true" } },
};

export interface FetchAlertModerationOptions {
  page?: number;
  signal?: AbortSignal;
}

/**
 * Pide una página de `GET /api/alerts/moderation/` (de a 12, de la más reciente a la más
 * antigua) con el filtro elegido. Solo Staff y Admin (`403` si no).
 */
export function fetchAlertModerationQueue(
  filter: AlertModerationFilter,
  options: FetchAlertModerationOptions = {},
): Promise<PaginatedResponse<AlertModerationItem>> {
  const { page = 1, signal } = options;
  const query = new URLSearchParams(ALERT_MODERATION_FILTERS[filter].query);
  if (page > 1) query.set("page", String(page));
  return requestWithAuth((headers) =>
    api.get<PaginatedResponse<AlertModerationItem>>(
      `alerts/moderation/?${query.toString()}`,
      { headers, signal },
    ),
  );
}

/** Oculta una alerta (es final). Sin motivo, el back guarda el genérico. */
export function hideAlert(
  alertId: number,
  reason = "",
): Promise<AlertModerationItem> {
  return requestWithAuth((headers) =>
    api.post<AlertModerationItem>(
      `alerts/${alertId}/hide/`,
      { reason },
      { headers },
    ),
  );
}

/** Nombre completo de quien publicó o moderó ("Tomás Gómez"); si no tiene, "Sin nombre". */
export function getFullName(person: {
  first_name: string;
  last_name: string;
}): string {
  return `${person.first_name} ${person.last_name}`.trim() || "Sin nombre";
}
