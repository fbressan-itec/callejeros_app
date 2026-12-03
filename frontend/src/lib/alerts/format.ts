import type { AlertPublisher, AlertSituation } from "@/lib/alerts/types";

export interface AlertSituationBadge {
  label: string;
  className: string;
}

/** Etiqueta de situación sobre la foto (`alerta.html`); el ámbar lleva texto oscuro (AA). */
export const ALERT_SITUATION_BADGES: Record<
  AlertSituation,
  AlertSituationBadge
> = {
  lost: { label: "Perdido", className: "bg-red-600 text-white" },
  sighted: { label: "Avistado", className: "bg-amber-500 text-amber-950" },
  emergency: { label: "🚨 Emergencia", className: "bg-rose-700 text-white" },
};

const MINUTE_MS = 60_000;
const HOUR_MS = 60 * MINUTE_MS;
const DAY_MS = 24 * HOUR_MS;

function pluralize(count: number, singular: string, plural: string): string {
  return `Hace ${count} ${count === 1 ? singular : plural}`;
}

/** "Recién publicado", "Hace 18 minutos", "Hace 2 horas", "Ayer" o "Hace 3 días" desde una fecha ISO. */
export function formatTimeAgo(isoDate: string, now: Date = new Date()): string {
  const elapsed = now.getTime() - new Date(isoDate).getTime();
  if (Number.isNaN(elapsed)) return "Reciente";
  if (elapsed < MINUTE_MS) return "Recién publicado";
  if (elapsed < HOUR_MS) {
    return pluralize(Math.floor(elapsed / MINUTE_MS), "minuto", "minutos");
  }
  if (elapsed < DAY_MS) {
    return pluralize(Math.floor(elapsed / HOUR_MS), "hora", "horas");
  }
  if (elapsed < 2 * DAY_MS) return "Ayer";
  return `Hace ${Math.floor(elapsed / DAY_MS)} días`;
}

/** Enlace `tel:` sin espacios ni guiones. */
export function getPhoneHref(phone: string): string {
  return `tel:${phone.replace(/[^0-9+]/g, "")}`;
}

/** Nombre corto ("Tomás G."), igual que en los comentarios; un refugio va completo. */
export function getAlertPublisherName(publisher: AlertPublisher): string {
  const firstName = publisher.first_name.trim();
  const lastName = publisher.last_name.trim();
  if (publisher.role.code === "verified_shelter") {
    return `${firstName} ${lastName}`.trim();
  }
  const initial = lastName ? `${lastName.charAt(0).toUpperCase()}.` : "";
  return `${firstName} ${initial}`.trim();
}
