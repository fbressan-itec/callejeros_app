import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import AlertsMap from "@/components/alerts/AlertsMap";
import type { AlertMapMarker } from "@/lib/alerts/types";

const MARKERS: AlertMapMarker[] = [
  {
    id: 1,
    title: "Perro en Plaza Roca",
    situation: "lost",
    latitude: -33.124,
    longitude: -64.349,
  },
  {
    id: 2,
    title: "Gatito en Banda Norte",
    situation: "sighted",
    latitude: -33.11,
    longitude: -64.34,
  },
  {
    id: 3,
    title: "Perrita herida",
    situation: "emergency",
    latitude: -33.13,
    longitude: -64.36,
  },
];

describe("AlertsMap", () => {
  const onOpen = vi.fn();

  beforeEach(() => onOpen.mockReset());

  it("dibuja cada alerta con el color de su situación", () => {
    render(<AlertsMap markers={MARKERS} onOpen={onOpen} />);
    const lost = screen.getByLabelText(
      "Ver alerta. Perdido: Perro en Plaza Roca",
    );
    const sighted = screen.getByLabelText(
      "Ver alerta. Avistado: Gatito en Banda Norte",
    );
    const emergency = screen.getByLabelText(
      "Ver alerta. Emergencia: Perrita herida",
    );
    expect(lost.firstChild).toHaveClass("bg-red-600");
    expect(sighted.firstChild).toHaveClass("bg-amber-500");
    expect(emergency.firstChild).toHaveClass("bg-rose-700");
  });

  it("abre la ficha con un clic, Enter o espacio", () => {
    render(<AlertsMap markers={MARKERS} onOpen={onOpen} />);
    const marker = screen.getByLabelText(/Gatito en Banda Norte/);
    fireEvent.click(marker);
    fireEvent.keyDown(marker, { key: "Enter" });
    fireEvent.keyDown(marker, { key: " " });
    fireEvent.keyDown(marker, { key: "Tab" });
    expect(onOpen).toHaveBeenCalledTimes(3);
    expect(onOpen).toHaveBeenCalledWith(2);
  });

  it("tiene nombre, botones de zoom y atribución de OpenStreetMap", () => {
    render(<AlertsMap markers={[]} onOpen={onOpen} />);
    expect(
      screen.getByRole("region", { name: "Mapa de alertas de Río Cuarto" }),
    ).toHaveAttribute("tabindex", "0");
    expect(
      screen.getByRole("button", { name: "Acercar el mapa" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Alejar el mapa" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "OpenStreetMap" })).toHaveAttribute(
      "href",
      "https://www.openstreetmap.org/copyright",
    );
  });
});
