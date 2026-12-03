import type { AlertSituation } from "@/lib/alerts/types";

/** Centro de Río Cuarto: punto de partida de los mapas. */
export const RIO_CUARTO_CENTER: [number, number] = [-33.1232, -64.3493];

export const OSM_TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";

export const OSM_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';

export interface AlertMapMarkerStyle {
  /** Etiqueta de la leyenda (`alerta.html`). */
  legend: string;
  /** Situación en singular, para el nombre accesible del marcador. */
  label: string;
  icon: string;
  className: string;
}

/** Color e ícono por situación: no se distinguen solo por el color. */
export const ALERT_MARKER_STYLES: Record<AlertSituation, AlertMapMarkerStyle> =
  {
    lost: {
      legend: "🔴 Perdidos",
      label: "Perdido",
      icon: "🐾",
      className: "bg-red-600 text-white",
    },
    sighted: {
      legend: "🟡 Avistados",
      label: "Avistado",
      icon: "👀",
      className: "bg-amber-500 text-amber-950",
    },
    emergency: {
      legend: "🚨 Emergencias",
      label: "Emergencia",
      icon: "🚨",
      className: "bg-rose-700 text-white",
    },
  };
