import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ReportAlertView } from "@/components/alerts/ReportAlertView";
import {
  AuthContext,
  type AuthContextValue,
} from "@/components/auth/AuthProvider";
import * as alertsApi from "@/lib/alerts/api";
import {
  ALERT_PHOTO_REQUIRED_ERROR,
  ALERT_PHOTO_SIZE_ERROR,
  ALERT_POINT_REQUIRED_ERROR,
} from "@/lib/alerts/form";
import type { MapPoint } from "@/lib/alerts/map";
import { buildAlert } from "@/lib/alerts/testing";
import { ApiError } from "@/lib/api/client";
import { IMAGE_MAX_BYTES } from "@/lib/api/images";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ back: vi.fn(), push: vi.fn() }),
  usePathname: () => "/alertas/reportar",
}));

// El mapa real tiene sus propios tests: acá alcanza con marcar un punto
vi.mock("@/components/alerts/AlertLocationPicker", () => ({
  AlertLocationPicker: ({
    onChange,
    error,
  }: {
    onChange: (point: MapPoint) => void;
    error?: string;
  }) => (
    <div>
      <button
        id="alert-point-locate"
        type="button"
        onClick={() => onChange({ latitude: -33.12, longitude: -64.34 })}
      >
        Marcar punto de prueba
      </button>
      {error ? <p role="alert">{error}</p> : null}
    </div>
  ),
}));

function makeAuth(): AuthContextValue {
  return {
    user: {
      id: 7,
      email: "miembro@callejeros.ar",
      first_name: "Sofía",
      last_name: "Pérez",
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

function renderView() {
  return render(
    <AuthContext.Provider value={makeAuth()}>
      <ReportAlertView />
    </AuthContext.Provider>,
  );
}

function selectPhoto(file: File) {
  fireEvent.change(screen.getByLabelText(/Foto del Animalito/), {
    target: { files: [file] },
  });
}

function fillForm() {
  selectPhoto(new File(["x"], "perro.jpg", { type: "image/jpeg" }));
  fireEvent.click(screen.getByRole("radio", { name: /Perdido/ }));
  fireEvent.change(screen.getByLabelText(/Título del Reporte/), {
    target: { value: "Perro con collar azul" },
  });
  fireEvent.change(screen.getByLabelText(/Ubicación en Río Cuarto/), {
    target: { value: "Plaza Roca" },
  });
  fireEvent.click(
    screen.getByRole("button", { name: "Marcar punto de prueba" }),
  );
  fireEvent.change(screen.getByLabelText(/Descripción y Señas/), {
    target: { value: "Se asustó con una bocina." },
  });
}

const submit = () =>
  fireEvent.click(
    screen.getByRole("button", { name: "🚨 Publicar Alerta Inmediatamente" }),
  );

describe("ReportAlertView", () => {
  const createSpy = vi.spyOn(alertsApi, "createAlert");

  beforeEach(() => {
    createSpy.mockReset().mockResolvedValue(buildAlert());
    vi.spyOn(URL, "createObjectURL").mockReturnValue("blob:foto");
    vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => {});
  });

  afterEach(() => {
    vi.mocked(URL.createObjectURL).mockRestore();
    vi.mocked(URL.revokeObjectURL).mockRestore();
  });

  it("muestra el título del maquetado y completa el teléfono de la cuenta", () => {
    renderView();
    expect(
      screen.getByRole("heading", { name: "Publicar Reporte de Mascota" }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText(/WhatsApp \/ Teléfono/)).toHaveValue(
      "358 4123456",
    );
    expect(screen.getByRole("radio", { name: /Perdido/ })).not.toBeChecked();
  });

  it("al enviar vacío avisa la foto, la situación y el punto", async () => {
    renderView();
    submit();
    expect(
      await screen.findByText(ALERT_PHOTO_REQUIRED_ERROR),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Elegí una situación: Perdido, Avistado o Emergencia."),
    ).toBeInTheDocument();
    expect(screen.getByText(ALERT_POINT_REQUIRED_ERROR)).toBeInTheDocument();
    expect(screen.getByText("El título es obligatorio.")).toBeInTheDocument();
    expect(createSpy).not.toHaveBeenCalled();
    // El foco va a la foto, que es el primer campo de la pantalla
    expect(screen.getByLabelText(/Foto del Animalito/)).toHaveFocus();
  });

  it("con la foto cargada, lleva el foco al primer campo con error", async () => {
    renderView();
    selectPhoto(new File(["x"], "perro.jpg", { type: "image/jpeg" }));
    submit();
    await waitFor(() =>
      expect(screen.getByRole("radio", { name: /Perdido/ })).toHaveFocus(),
    );
  });

  it("si solo falta el punto, lleva el foco a los botones del mapa", async () => {
    renderView();
    selectPhoto(new File(["x"], "perro.jpg", { type: "image/jpeg" }));
    fireEvent.click(screen.getByRole("radio", { name: /Perdido/ }));
    fireEvent.change(screen.getByLabelText(/Título del Reporte/), {
      target: { value: "Perro con collar azul" },
    });
    fireEvent.change(screen.getByLabelText(/Ubicación en Río Cuarto/), {
      target: { value: "Plaza Roca" },
    });
    fireEvent.change(screen.getByLabelText(/Descripción y Señas/), {
      target: { value: "Se asustó con una bocina." },
    });
    submit();
    expect(
      await screen.findByText(ALERT_POINT_REQUIRED_ERROR),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Marcar punto de prueba" }),
    ).toHaveFocus();
  });

  it("no acepta una foto de más de 5 MB y deja quitarla", () => {
    renderView();
    selectPhoto(
      new File([new Uint8Array(IMAGE_MAX_BYTES + 1)], "grande.jpg", {
        type: "image/jpeg",
      }),
    );
    expect(screen.getByText(ALERT_PHOTO_SIZE_ERROR)).toBeInTheDocument();

    selectPhoto(new File(["x"], "perro.png", { type: "image/png" }));
    expect(screen.queryByText(ALERT_PHOTO_SIZE_ERROR)).not.toBeInTheDocument();
    expect(screen.getByText("✓ Foto cargada exitosamente")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Quitar foto" }));
    expect(
      screen.getByText("Tocá para sacar o elegir una foto"),
    ).toBeInTheDocument();
  });

  it("publica, deshabilita el botón mientras envía y muestra el aviso final", async () => {
    let resolve: () => void = () => {};
    createSpy.mockReturnValue(
      new Promise((done) => {
        resolve = () => done(buildAlert());
      }),
    );
    renderView();
    fillForm();
    submit();

    const busy = await screen.findByRole("button", { name: "Publicando..." });
    expect(busy).toBeDisabled();

    const formData = createSpy.mock.calls[0]?.[0] as FormData;
    expect(formData.get("situation")).toBe("lost");
    expect(formData.get("location_text")).toBe("Plaza Roca");
    expect(formData.get("latitude")).toBe("-33.12");
    expect(formData.get("photo")).toBeInstanceOf(File);

    resolve();
    expect(
      await screen.findByRole("dialog", { name: "¡Alerta Publicada!" }),
    ).toBeInTheDocument();
    const link = screen.getByRole("link", {
      name: "Ver en el listado de alertas",
    });
    expect(link).toHaveAttribute("href", "/alertas#listado");
    expect(link).toHaveFocus();
  });

  it("muestra los errores del back junto a cada campo o arriba", async () => {
    createSpy
      .mockRejectedValueOnce(
        new ApiError(400, "Datos inválidos", {
          title: ["El título no puede superar los 100 caracteres."],
          photo: [
            "El archivo debe ser una imagen válida en formato JPG, PNG o WEBP.",
          ],
        }),
      )
      .mockRejectedValueOnce(new ApiError(500, "Falló el servidor"));
    renderView();
    fillForm();
    submit();
    expect(
      await screen.findByText("El título no puede superar los 100 caracteres."),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "El archivo debe ser una imagen válida en formato JPG, PNG o WEBP.",
      ),
    ).toBeInTheDocument();

    selectPhoto(new File(["x"], "perro.jpg", { type: "image/jpeg" }));
    submit();
    await waitFor(() =>
      expect(screen.getByText("Falló el servidor")).toBeInTheDocument(),
    );
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});
