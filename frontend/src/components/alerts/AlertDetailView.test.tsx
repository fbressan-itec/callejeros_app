import { fireEvent, render, screen, within } from "@testing-library/react";
import type { ReactElement } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AlertDetailView } from "@/components/alerts/AlertDetailView";
import {
  AuthContext,
  type AuthContextValue,
} from "@/components/auth/AuthProvider";
import * as alertsApi from "@/lib/alerts/api";
import { buildAlert } from "@/lib/alerts/testing";
import { ApiError } from "@/lib/api/client";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ back: vi.fn() }),
  usePathname: () => "/alertas/1",
}));

function renderAs(userId: number, ui: ReactElement) {
  const auth: AuthContextValue = {
    user: {
      id: userId,
      email: "miembro@callejeros.ar",
      first_name: "Tomás",
      last_name: "Gómez",
      phone: "358 4123456",
      is_phone_verified: true,
      photo: null,
      role: { code: "member", name: "Miembro" },
    },
    isAuthenticated: true,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
    setSession: vi.fn(),
  };
  return render(<AuthContext.Provider value={auth}>{ui}</AuthContext.Provider>);
}

describe("AlertDetailView", () => {
  const fetchSpy = vi.spyOn(alertsApi, "fetchAlertById");
  const resolveSpy = vi.spyOn(alertsApi, "resolveAlert");

  beforeEach(() => {
    fetchSpy.mockReset();
    resolveSpy.mockReset();
    document.body.className = "";
  });

  it("quien publicó la marca como resuelta con confirmación", async () => {
    fetchSpy.mockResolvedValue(buildAlert());
    resolveSpy.mockResolvedValueOnce(
      buildAlert({ status: "resolved", resolved_at: "2026-12-03T13:00:00Z" }),
    );
    renderAs(2, <AlertDetailView rawId="1" />);

    fireEvent.click(
      await screen.findByRole("button", { name: "✅ Marcar como resuelta" }),
    );
    const dialog = screen.getByRole("dialog", {
      name: "Marcar como resuelta",
    });
    expect(dialog).toHaveTextContent("No se puede deshacer.");
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Marcar como resuelta" }),
    );

    expect(
      await screen.findByText(/Marcaste tu alerta como resuelta/),
    ).toHaveFocus();
    expect(resolveSpy).toHaveBeenCalledWith(1);
    expect(screen.getByText("Resuelta")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "✅ Marcar como resuelta" }),
    ).not.toBeInTheDocument();
  });

  it("cancelar no la resuelve", async () => {
    fetchSpy.mockResolvedValue(buildAlert());
    renderAs(2, <AlertDetailView rawId="1" />);

    fireEvent.click(
      await screen.findByRole("button", { name: "✅ Marcar como resuelta" }),
    );
    fireEvent.click(screen.getByRole("button", { name: "Cancelar" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(resolveSpy).not.toHaveBeenCalled();
  });

  it("otra persona, o una alerta ya resuelta, no muestran el botón", async () => {
    fetchSpy.mockResolvedValue(buildAlert());
    const { unmount } = renderAs(99, <AlertDetailView rawId="1" />);
    expect(await screen.findByText("Plaza Roca (Centro)")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "✅ Marcar como resuelta" }),
    ).not.toBeInTheDocument();
    unmount();

    fetchSpy.mockResolvedValue(buildAlert({ status: "resolved" }));
    renderAs(2, <AlertDetailView rawId="1" />);
    expect(await screen.findByText("Resuelta")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "✅ Marcar como resuelta" }),
    ).not.toBeInTheDocument();
  });

  it("muestra LoadingScreen y después los datos con la insignia de rol", async () => {
    fetchSpy.mockResolvedValue(
      buildAlert({
        published_by: {
          id: 3,
          first_name: "Refugio",
          last_name: "Patitas",
          role: { code: "verified_shelter", name: "Refugio verificado" },
        },
      }),
    );
    render(<AlertDetailView rawId="1" />);
    expect(screen.getByRole("status")).toHaveTextContent("Cargando alerta...");

    expect(await screen.findByText("Plaza Roca (Centro)")).toBeInTheDocument();
    expect(screen.getByText("Refugio Patitas")).toBeInTheDocument();
    expect(screen.getByText("Refugio verificado")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Llamar/ })).toHaveAttribute(
      "href",
      "tel:3584123456",
    );
    expect(screen.queryByText("Resuelta")).not.toBeInTheDocument();
  });

  it("avisa si el autor ocultó su teléfono", async () => {
    fetchSpy.mockResolvedValue(buildAlert({ contact_phone: null }));
    render(<AlertDetailView rawId="1" />);
    expect(
      await screen.findByText("Quien publicó prefirió no mostrar su teléfono."),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: /Llamar/ }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Copiar" }),
    ).not.toBeInTheDocument();
  });

  it("marca las resueltas", async () => {
    fetchSpy.mockResolvedValue(buildAlert({ status: "resolved" }));
    render(<AlertDetailView rawId="1" />);
    expect(await screen.findByText("Resuelta")).toBeInTheDocument();
  });

  it("copia el teléfono y avisa en el botón", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    fetchSpy.mockResolvedValue(buildAlert());
    render(<AlertDetailView rawId="1" />);

    fireEvent.click(await screen.findByRole("button", { name: "Copiar" }));
    expect(await screen.findByText("✓ Copiado")).toBeInTheDocument();
    expect(writeText).toHaveBeenCalledWith("358 4123456");
    vi.unstubAllGlobals();
  });

  it("no pide nada con un id inválido", () => {
    render(<AlertDetailView rawId="abc" />);
    expect(screen.getByText("No encontramos esta alerta")).toBeInTheDocument();
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it("muestra no encontrada ante un 404", async () => {
    fetchSpy.mockRejectedValue(new ApiError(404, "No existe"));
    render(<AlertDetailView rawId="9" />);
    expect(
      await screen.findByText("No encontramos esta alerta"),
    ).toBeInTheDocument();
  });

  it("muestra el error y reintenta", async () => {
    fetchSpy.mockRejectedValueOnce(new ApiError(500, "Falló el servidor"));
    fetchSpy.mockResolvedValueOnce(buildAlert());
    render(<AlertDetailView rawId="1" />);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Falló el servidor",
    );
    fireEvent.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(await screen.findByText("Plaza Roca (Centro)")).toBeInTheDocument();
  });
});
