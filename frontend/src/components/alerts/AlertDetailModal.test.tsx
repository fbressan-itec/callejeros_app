import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AlertDetailModal } from "@/components/alerts/AlertDetailModal";
import {
  AuthContext,
  type AuthContextValue,
} from "@/components/auth/AuthProvider";
import * as alertsApi from "@/lib/alerts/api";
import { buildAlert } from "@/lib/alerts/testing";

function makeAuth(): AuthContextValue {
  return {
    user: {
      id: 2,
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
}

describe("AlertDetailModal", () => {
  const fetchSpy = vi.spyOn(alertsApi, "fetchAlertById");
  const resolveSpy = vi.spyOn(alertsApi, "resolveAlert");

  beforeEach(() => {
    fetchSpy.mockReset().mockResolvedValue(buildAlert());
    resolveSpy.mockReset();
    document.body.className = "";
  });

  function renderModal(onClose = vi.fn(), onResolved = vi.fn()) {
    render(
      <AuthContext.Provider value={makeAuth()}>
        <AlertDetailModal
          alertId={1}
          onClose={onClose}
          onResolved={onResolved}
        />
      </AuthContext.Provider>,
    );
    return { onClose, onResolved };
  }

  it("con la confirmación abierta, Escape cierra solo la confirmación", async () => {
    const { onClose } = renderModal();
    fireEvent.click(
      await screen.findByRole("button", { name: "✅ Marcar como resuelta" }),
    );
    expect(screen.getByRole("button", { name: "Cancelar" })).toHaveFocus();

    fireEvent.keyDown(document, { key: "Escape" });
    expect(
      screen.queryByRole("dialog", { name: "Marcar como resuelta" }),
    ).not.toBeInTheDocument();
    expect(onClose).not.toHaveBeenCalled();
    // La ficha sigue abierta y el fondo sigue sin scroll
    expect(document.body).toHaveClass("overflow-hidden");

    fireEvent.keyDown(document, { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("avisa al listado cuando quien publicó la resuelve", async () => {
    const resolved = buildAlert({ status: "resolved" });
    resolveSpy.mockResolvedValueOnce(resolved);
    const { onResolved } = renderModal();

    fireEvent.click(
      await screen.findByRole("button", { name: "✅ Marcar como resuelta" }),
    );
    fireEvent.click(
      screen.getAllByRole("button", { name: "Marcar como resuelta" })[0]!,
    );
    expect(
      await screen.findByText(/Marcaste tu alerta como resuelta/),
    ).toBeInTheDocument();
    expect(onResolved).toHaveBeenCalledWith(resolved);
  });
});
