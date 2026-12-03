import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  AlertLocationPicker,
  GEOLOCATION_DENIED_ERROR,
} from "@/components/alerts/AlertLocationPicker";
import type { MapPoint } from "@/lib/alerts/map";

function Harness({ onChange }: { onChange: (point: MapPoint) => void }) {
  const [value, setValue] = useState<MapPoint | null>(null);
  return (
    <AlertLocationPicker
      value={value}
      onChange={(point) => {
        setValue(point);
        onChange(point);
      }}
    />
  );
}

async function renderPicker() {
  const onChange = vi.fn();
  render(<Harness onChange={onChange} />);
  // El mapa se carga aparte (solo en el navegador)
  await screen.findByRole(
    "region",
    { name: "Mapa para marcar dónde está el animal" },
    { timeout: 10_000 },
  );
  return onChange;
}

function mockGeolocation(
  getCurrentPosition: Geolocation["getCurrentPosition"],
) {
  Object.defineProperty(navigator, "geolocation", {
    configurable: true,
    value: { getCurrentPosition },
  });
}

describe("AlertLocationPicker", () => {
  afterEach(() => {
    Reflect.deleteProperty(navigator, "geolocation");
  });

  it("explica que se guarda la cuadra y marca el centro con el teclado", async () => {
    const onChange = await renderPicker();
    expect(
      screen.getByText(/Guardamos solo la cuadra, no la dirección exacta/),
    ).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole("button", { name: "➕ Marcar el centro del mapa" }),
    );
    expect(onChange).toHaveBeenCalledWith({
      latitude: expect.closeTo(-33.1232, 3),
      longitude: expect.closeTo(-64.3493, 3),
    });
    expect(screen.getByText("✓ Punto marcado en el mapa.")).toBeInTheDocument();
  }, 15_000);

  it("usa mi ubicación y avisa si queda lejos de Río Cuarto", async () => {
    mockGeolocation((success) =>
      success({
        coords: { latitude: -31.42, longitude: -64.19 },
      } as GeolocationPosition),
    );
    const onChange = await renderPicker();
    fireEvent.click(
      screen.getByRole("button", { name: "📍 Usar mi ubicación" }),
    );
    expect(onChange).toHaveBeenCalledWith({
      latitude: -31.42,
      longitude: -64.19,
    });
    expect(
      screen.getByText(/El punto quedó lejos de Río Cuarto/),
    ).toBeInTheDocument();
  }, 15_000);

  it("avisa si no hay permiso para usar la ubicación", async () => {
    mockGeolocation((_success, error) =>
      error?.({
        code: 1,
        PERMISSION_DENIED: 1,
      } as GeolocationPositionError),
    );
    const onChange = await renderPicker();
    fireEvent.click(
      screen.getByRole("button", { name: "📍 Usar mi ubicación" }),
    );
    expect(screen.getByRole("alert")).toHaveTextContent(
      GEOLOCATION_DENIED_ERROR,
    );
    expect(onChange).not.toHaveBeenCalled();
  }, 15_000);
});
