import { describe, expect, it } from "vitest";

import { getDistanceKm, isFarFromRioCuarto } from "@/lib/alerts/map";

describe("mapa de alertas", () => {
  it("mide la distancia entre dos puntos", () => {
    // Río Cuarto → Córdoba capital: unos 190 km en línea recta
    const distance = getDistanceKm(
      { latitude: -33.1232, longitude: -64.3493 },
      { latitude: -31.4201, longitude: -64.1888 },
    );
    expect(distance).toBeGreaterThan(185);
    expect(distance).toBeLessThan(195);
  });

  it("avisa solo si el punto queda lejos de Río Cuarto", () => {
    expect(isFarFromRioCuarto({ latitude: -33.11, longitude: -64.34 })).toBe(
      false,
    );
    expect(isFarFromRioCuarto({ latitude: -31.42, longitude: -64.19 })).toBe(
      true,
    );
  });
});
