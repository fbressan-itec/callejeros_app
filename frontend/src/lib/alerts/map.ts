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

export interface MapPoint {
  latitude: number;
  longitude: number;
}

/** Más allá de esta distancia del centro, el punto ya no parece de Río Cuarto. */
export const FAR_FROM_RIO_CUARTO_KM = 15;

const EARTH_RADIUS_KM = 6371;

function toRadians(degrees: number): number {
  return (degrees * Math.PI) / 180;
}

/** Distancia en kilómetros entre dos puntos (fórmula del haversine). */
export function getDistanceKm(from: MapPoint, to: MapPoint): number {
  const deltaLat = toRadians(to.latitude - from.latitude);
  const deltaLng = toRadians(to.longitude - from.longitude);
  const a =
    Math.sin(deltaLat / 2) ** 2 +
    Math.cos(toRadians(from.latitude)) *
      Math.cos(toRadians(to.latitude)) *
      Math.sin(deltaLng / 2) ** 2;
  return 2 * EARTH_RADIUS_KM * Math.asin(Math.sqrt(a));
}

/** Avisa si el punto marcado quedó lejos de la ciudad (se puede publicar igual). */
export function isFarFromRioCuarto(point: MapPoint): boolean {
  const [latitude, longitude] = RIO_CUARTO_CENTER;
  return getDistanceKm({ latitude, longitude }, point) > FAR_FROM_RIO_CUARTO_KM;
}
