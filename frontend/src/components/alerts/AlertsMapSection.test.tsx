import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AlertsMapSection } from "@/components/alerts/AlertsMapSection";
import * as alertsApi from "@/lib/alerts/api";
import { ApiError } from "@/lib/api/client";

const MARKER = {
  id: 5,
  title: "Perro en Plaza Roca",
  situation: "lost",
  latitude: -33.124,
  longitude: -64.349,
} as const;

describe("AlertsMapSection", () => {
  const markersSpy = vi.spyOn(alertsApi, "fetchAlertMarkers");

  beforeEach(() => {
    markersSpy.mockReset().mockResolvedValue([MARKER]);
  });

  it("muestra el título, la leyenda y el mapa al terminar de cargar", async () => {
    const onOpen = vi.fn();
    render(<AlertsMapSection onOpen={onOpen} />);
    expect(
      screen.getByRole("heading", {
        name: "📍 Mapa en Tiempo Real — Río Cuarto",
      }),
    ).toBeInTheDocument();
    for (const label of ["🔴 Perdidos", "🟡 Avistados", "🚨 Emergencias"]) {
      expect(screen.getByText(label)).toBeInTheDocument();
    }
    expect(screen.getByRole("status")).toHaveTextContent("Cargando mapa...");

    fireEvent.click(
      await screen.findByLabelText(/Perro en Plaza Roca/, undefined, {
        timeout: 10_000,
      }),
    );
    expect(onOpen).toHaveBeenCalledWith(5);
  }, 15_000);

  it("muestra el error y reintenta", async () => {
    markersSpy.mockRejectedValueOnce(new ApiError(500, "Falló el servidor"));
    render(<AlertsMapSection onOpen={vi.fn()} />);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Falló el servidor",
    );
    fireEvent.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(
      await screen.findByLabelText(/Perro en Plaza Roca/),
    ).toBeInTheDocument();
  });
});
