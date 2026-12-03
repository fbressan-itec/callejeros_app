import type { UserRoleCode } from "@/components/layout/MobileMenu";

export type AlertSituation = "lost" | "sighted" | "emergency";
export type AlertSpecies = "dog" | "cat" | "other";
export type AlertStatus = "open" | "resolved";

export interface AlertPublisher {
  id: number;
  first_name: string;
  last_name: string;
  role: { code: UserRoleCode; name: string };
}

/** Alerta de `GET /api/alerts/` y `GET /api/alerts/{id}/` (misma forma). */
export interface AlertItem {
  id: number;
  title: string;
  situation: AlertSituation;
  species: AlertSpecies;
  location_text: string;
  latitude: number;
  longitude: number;
  description: string;
  /** `null` si el autor apagó "Mostrar mi teléfono en mis alertas". */
  contact_phone: string | null;
  photo: string;
  status: AlertStatus;
  published_by: AlertPublisher;
  created_at: string;
  resolved_at: string | null;
  comments_count: number;
}

/** Alerta del panel de Staff (`GET /api/alerts/moderation/`): suma la moderación. */
export interface AlertModerationItem extends AlertItem {
  /** `false` si la cuenta del autor está desactivada (su alerta no se ve en lo público). */
  author_is_active: boolean;
  resolved_by: AlertPublisher | null;
  is_hidden: boolean;
  hidden_by: AlertPublisher | null;
  hidden_reason: string;
  hidden_at: string | null;
}

/** Marcador de `GET /api/alerts/map/`: solo alertas abiertas y visibles. */
export type AlertMapMarker = Pick<
  AlertItem,
  "id" | "title" | "situation" | "latitude" | "longitude"
>;
