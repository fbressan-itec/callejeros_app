import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AlertsView } from "@/components/alerts/AlertsView";
import * as alertsApi from "@/lib/alerts/api";
import { buildAlert } from "@/lib/alerts/testing";
import type { AlertItem } from "@/lib/alerts/types";
import { ApiError } from "@/lib/api/client";

let pathname = "/alertas";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ back: vi.fn() }),
  usePathname: () => pathname,
}));

// El mapa tiene sus propios tests
vi.mock("@/components/alerts/AlertsMapSection", () => ({
  AlertsMapSection: () => null,
}));

function makePage(results: AlertItem[], overrides = {}) {
  return {
    count: results.length,
    next: null,
    previous: null,
    results,
    ...overrides,
  };
}

describe("AlertsView", () => {
  const listSpy = vi.spyOn(alertsApi, "fetchAlerts");
  const detailSpy = vi.spyOn(alertsApi, "fetchAlertById");
  const pushSpy = vi.spyOn(window.history, "pushState");
  const backSpy = vi.spyOn(window.history, "back");

  beforeEach(() => {
    pathname = "/alertas";
    listSpy.mockReset().mockResolvedValue(makePage([buildAlert()]));
    detailSpy.mockReset().mockResolvedValue(buildAlert());
    pushSpy.mockReset().mockImplementation(() => {});
    backSpy.mockReset().mockImplementation(() => {});
    Element.prototype.scrollIntoView = vi.fn();
  });

  it("muestra LoadingScreen y después las tarjetas", async () => {
    render(<AlertsView />);
    expect(screen.getByRole("status")).toHaveTextContent("Cargando alertas...");
    expect(
      await screen.findByRole("heading", {
        name: "Perro mestizo extraviado en Plaza Roca",
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("Perdido")).toBeInTheDocument();
  });

  it.each([
    ["🚨 Emergencia", { situation: "emergency" }],
    ["🔴 Perdidos", { situation: "lost" }],
    ["🟡 Avistados", { situation: "sighted" }],
    ["✅ Resueltas", { status: "resolved" }],
  ])("filtra con %s", async (label, params) => {
    render(<AlertsView />);
    await screen.findByRole("heading", { level: 3 });
    fireEvent.click(screen.getByRole("button", { name: label }));
    expect(screen.getByRole("button", { name: label })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(listSpy).toHaveBeenLastCalledWith(
      { ...params, page: 1 },
      expect.anything(),
    );
    await screen.findByRole("heading", { level: 3 });
  });

  it("muestra el estado vacío", async () => {
    listSpy.mockResolvedValue(makePage([]));
    render(<AlertsView />);
    expect(
      await screen.findByText("No hay alertas en esta categoría actualmente."),
    ).toBeInTheDocument();
  });

  it("muestra el error y reintenta", async () => {
    listSpy.mockRejectedValueOnce(new ApiError(500, "Falló el servidor"));
    render(<AlertsView />);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Falló el servidor",
    );
    fireEvent.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(
      await screen.findByRole("heading", { level: 3 }),
    ).toBeInTheDocument();
  });

  it("cambia de página y vuelve a la primera al filtrar", async () => {
    listSpy.mockResolvedValue(
      makePage([buildAlert()], { count: 20, next: "?page=2" }),
    );
    render(<AlertsView />);
    fireEvent.click(await screen.findByRole("button", { name: "Siguiente" }));
    expect(await screen.findByText("Página 2 de 2")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Todas" }));
    expect(await screen.findByText("Página 1 de 2")).toBeInTheDocument();
  });

  it("abre la ficha con su dirección desde la tarjeta y desde el enlace", async () => {
    render(<AlertsView />);
    fireEvent.click(await screen.findByRole("heading", { level: 3 }));
    fireEvent.click(screen.getByRole("link", { name: /Ver detalle/ }));
    expect(pushSpy).toHaveBeenCalledTimes(2);
    expect(pushSpy).toHaveBeenLastCalledWith(null, "", "/alertas/1");
  });

  it("llamar no abre la ficha", async () => {
    render(<AlertsView />);
    fireEvent.click(await screen.findByRole("link", { name: /Llamar/ }));
    expect(pushSpy).not.toHaveBeenCalled();
  });

  it("no muestra llamar ni copiar sin teléfono", async () => {
    listSpy.mockResolvedValue(makePage([buildAlert({ contact_phone: null })]));
    render(<AlertsView />);
    await screen.findByRole("heading", { level: 3 });
    expect(
      screen.queryByRole("link", { name: /Llamar/ }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Copiar" }),
    ).not.toBeInTheDocument();
  });

  it("con /alertas/1 muestra la ventana y la cierra con volver, Escape o afuera", async () => {
    pathname = "/alertas/1";
    render(<AlertsView />);
    const dialog = await screen.findByRole("dialog");
    await waitFor(() =>
      expect(dialog).toHaveTextContent("Contacto de quien publicó"),
    );
    const close = screen.getByRole("button", {
      name: "Volver al listado de alertas",
    });
    expect(close).toHaveFocus();

    fireEvent.click(close);
    fireEvent.keyDown(document, { key: "Escape" });
    fireEvent.click(dialog);
    expect(backSpy).toHaveBeenCalledTimes(3);
  });

  it("mantiene el foco dentro de la ventana", async () => {
    pathname = "/alertas/1";
    render(<AlertsView />);
    const dialog = await screen.findByRole("dialog");
    await waitFor(() =>
      expect(dialog).toHaveTextContent("Contacto de quien publicó"),
    );
    const close = screen.getByRole("button", {
      name: "Volver al listado de alertas",
    });
    fireEvent.keyDown(close, { key: "Tab", shiftKey: true });
    const copy = dialog.querySelector("button[title='Copiar Teléfono']");
    expect(copy).toHaveFocus();
    fireEvent.keyDown(copy as Element, { key: "Tab" });
    expect(close).toHaveFocus();
  });
});
