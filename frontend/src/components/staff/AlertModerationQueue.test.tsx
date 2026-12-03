import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AlertModerationQueue } from "@/components/staff/AlertModerationQueue";
import { StaffPanel } from "@/components/staff/StaffPanel";
import { DEFAULT_HIDDEN_REASON } from "@/lib/alerts/moderation";
import { buildModerationAlert } from "@/lib/alerts/testing";
import type { AlertModerationItem } from "@/lib/alerts/types";
import { ApiError } from "@/lib/api/client";
import type { PaginatedResponse } from "@/lib/api/pagination";

const fetchQueueMock = vi.fn();
const hideMock = vi.fn();
const resolveMock = vi.fn();

vi.mock("@/lib/alerts/moderation", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/alerts/moderation")>()),
  fetchAlertModerationQueue: (...args: unknown[]) => fetchQueueMock(...args),
  hideAlert: (...args: unknown[]) => hideMock(...args),
}));

vi.mock("@/lib/alerts/api", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/alerts/api")>()),
  resolveAlert: (...args: unknown[]) => resolveMock(...args),
}));

vi.mock("@/lib/adoptions/api", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/adoptions/api")>()),
  fetchAdoptionReviewQueue: () => new Promise(() => {}),
}));

function page(
  results: AlertModerationItem[],
): PaginatedResponse<AlertModerationItem> {
  return { count: results.length, next: null, previous: null, results };
}

const ALERT = buildModerationAlert({ id: 5, title: "Perro en Plaza Roca" });

function findCard(name = "Perro en Plaza Roca") {
  return screen.findByRole("article", { name });
}

describe("AlertModerationQueue", () => {
  beforeEach(() => {
    fetchQueueMock.mockReset();
    hideMock.mockReset();
    resolveMock.mockReset();
    document.body.className = "";
  });

  it("aparece como pestaña del panel de Staff", async () => {
    fetchQueueMock.mockResolvedValue(page([]));
    render(<StaffPanel />);

    fireEvent.click(screen.getByRole("tab", { name: "🚨 Alertas" }));

    expect(
      await screen.findByText("No hay alertas abiertas."),
    ).toBeInTheDocument();
  });

  it("arranca con las abiertas y muestra LoadingScreen mientras carga", async () => {
    fetchQueueMock.mockResolvedValueOnce(page([ALERT]));
    render(<AlertModerationQueue />);

    expect(screen.getByText("Cargando alertas...")).toBeInTheDocument();
    const card = await findCard();
    expect(fetchQueueMock).toHaveBeenCalledWith("open", expect.anything());
    expect(screen.getByRole("button", { name: "🚨 Abiertas" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(card).toHaveTextContent("Alerta abierta");
    expect(card).toHaveTextContent("Tomás Gómez");
    expect(card).toHaveTextContent("Plaza Roca (Centro)");
    expect(
      within(card).getByRole("link", { name: "Ver la ficha de la alerta" }),
    ).toHaveAttribute("href", "/alertas/5");
    expect(screen.getByText(/1 alerta abierta/)).toBeInTheDocument();
  });

  it("cambia de filtro y vuelve a pedir la lista", async () => {
    fetchQueueMock.mockResolvedValue(page([]));
    render(<AlertModerationQueue />);
    await screen.findByText("No hay alertas abiertas.");

    fireEvent.click(screen.getByRole("button", { name: "🚫 Ocultas" }));
    expect(
      await screen.findByText("No hay alertas ocultas."),
    ).toBeInTheDocument();
    expect(fetchQueueMock).toHaveBeenLastCalledWith(
      "hidden",
      expect.anything(),
    );
  });

  it("marca una alerta como resuelta con confirmación y avisa", async () => {
    fetchQueueMock
      .mockResolvedValueOnce(page([ALERT]))
      .mockResolvedValueOnce(page([]));
    resolveMock.mockResolvedValueOnce({ ...ALERT, status: "resolved" });
    render(<AlertModerationQueue />);
    const card = await findCard();

    fireEvent.click(
      within(card).getByRole("button", { name: "Marcar como resuelta" }),
    );
    const dialog = screen.getByRole("dialog", {
      name: "Marcar como resuelta",
    });
    expect(dialog).toHaveTextContent("No se puede deshacer.");
    expect(
      within(dialog).getByRole("button", { name: "Cancelar" }),
    ).toHaveFocus();

    fireEvent.click(
      within(dialog).getByRole("button", { name: "Marcar como resuelta" }),
    );
    expect(
      await screen.findByText(
        /Marcaste como resuelta la alerta "Perro en Plaza Roca"/,
      ),
    ).toBeInTheDocument();
    expect(resolveMock).toHaveBeenCalledWith(5);
    expect(fetchQueueMock).toHaveBeenCalledTimes(2);
  });

  it("oculta una alerta con el motivo escrito", async () => {
    fetchQueueMock
      .mockResolvedValueOnce(page([ALERT]))
      .mockResolvedValueOnce(page([]));
    hideMock.mockResolvedValueOnce({ ...ALERT, is_hidden: true });
    render(<AlertModerationQueue />);
    const card = await findCard();

    fireEvent.click(within(card).getByRole("button", { name: "Ocultar" }));
    const dialog = screen.getByRole("dialog", { name: "Ocultar alerta" });
    expect(dialog).toHaveTextContent("No se puede deshacer.");
    expect(dialog).toHaveTextContent(DEFAULT_HIDDEN_REASON);
    fireEvent.change(within(dialog).getByLabelText("Motivo (opcional)"), {
      target: { value: "Es una publicidad." },
    });
    fireEvent.click(within(dialog).getByRole("button", { name: "Ocultar" }));

    expect(
      await screen.findByText(/Ocultaste la alerta "Perro en Plaza Roca"/),
    ).toBeInTheDocument();
    expect(hideMock).toHaveBeenCalledWith(5, "Es una publicidad.");
  });

  it("muestra el error del back en el modal y vuelve a pedir la lista al cerrar", async () => {
    fetchQueueMock.mockResolvedValue(page([ALERT]));
    resolveMock.mockRejectedValueOnce(
      new ApiError(400, "La alerta ya está resuelta.", {
        detail: ["La alerta ya está resuelta."],
      }),
    );
    render(<AlertModerationQueue />);
    const card = await findCard();

    fireEvent.click(
      within(card).getByRole("button", { name: "Marcar como resuelta" }),
    );
    const dialog = screen.getByRole("dialog", {
      name: "Marcar como resuelta",
    });
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Marcar como resuelta" }),
    );
    expect(
      await within(dialog).findByText("La alerta ya está resuelta."),
    ).toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole("button", { name: "Cancelar" }));
    await waitFor(() => expect(fetchQueueMock).toHaveBeenCalledTimes(2));
  });

  it("una resuelta solo se puede ocultar y una oculta muestra el motivo sin botones", async () => {
    fetchQueueMock.mockResolvedValueOnce(
      page([
        buildModerationAlert({
          id: 6,
          title: "Gata en la Costanera",
          status: "resolved",
          resolved_at: "2026-12-02T10:00:00Z",
          resolved_by: {
            id: 9,
            first_name: "Lucía",
            last_name: "Staff",
            role: { code: "staff", name: "Staff" },
          },
        }),
        buildModerationAlert({
          id: 7,
          title: "Publicidad",
          is_hidden: true,
          hidden_reason: "Es una publicidad.",
          author_is_active: false,
        }),
      ]),
    );
    render(<AlertModerationQueue />);

    const resolved = await findCard("Gata en la Costanera");
    expect(resolved).toHaveTextContent("Alerta resuelta");
    expect(resolved).toHaveTextContent("por Lucía Staff");
    expect(
      within(resolved).queryByRole("button", { name: "Marcar como resuelta" }),
    ).not.toBeInTheDocument();
    expect(
      within(resolved).getByRole("button", { name: "Ocultar" }),
    ).toBeInTheDocument();

    const hidden = await findCard("Publicidad");
    expect(hidden).toHaveTextContent("Alerta oculta");
    expect(hidden).toHaveTextContent("Motivo: Es una publicidad.");
    expect(hidden).toHaveTextContent("cuenta desactivada");
    expect(within(hidden).queryByRole("button")).not.toBeInTheDocument();
  });

  it("muestra el error y vuelve a pedir la lista al reintentar", async () => {
    fetchQueueMock
      .mockRejectedValueOnce(new ApiError(500, "Error del servidor."))
      .mockResolvedValueOnce(page([]));
    render(<AlertModerationQueue />);

    expect(
      await screen.findByText("No pudimos cargar las alertas"),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(
      await screen.findByText("No hay alertas abiertas."),
    ).toBeInTheDocument();
  });
});
