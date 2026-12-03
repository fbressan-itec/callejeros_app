import type { AlertItem } from "@/lib/alerts/types";

/** Alerta de ejemplo para tests; se pisa lo que haga falta. */
export function buildAlert(overrides: Partial<AlertItem> = {}): AlertItem {
  return {
    id: 1,
    title: "Perro mestizo extraviado en Plaza Roca",
    situation: "lost",
    species: "dog",
    location_text: "Plaza Roca (Centro)",
    latitude: -33.124,
    longitude: -64.349,
    description: "Mestizo mediano color canela con collar azul.",
    contact_phone: "358 4123456",
    photo: "/media/alerts/photos/perro.jpg",
    status: "open",
    published_by: {
      id: 2,
      first_name: "Tomás",
      last_name: "Gómez",
      role: { code: "member", name: "Miembro" },
    },
    created_at: "2026-12-03T12:00:00Z",
    resolved_at: null,
    comments_count: 0,
    ...overrides,
  };
}
