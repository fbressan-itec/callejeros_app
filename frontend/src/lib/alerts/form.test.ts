import { describe, expect, it } from "vitest";

import {
  ALERT_PHOTO_FORMAT_ERROR,
  ALERT_PHOTO_SIZE_ERROR,
  ALERT_POINT_REQUIRED_ERROR,
  alertFormSchema,
  type AlertFormValues,
  buildCreateAlertFormData,
  DEFAULT_ALERT_FORM_VALUES,
  validateAlertPhotoFile,
} from "@/lib/alerts/form";
import { IMAGE_MAX_BYTES } from "@/lib/api/images";

const VALID: AlertFormValues = {
  situation: "lost",
  species: "cat",
  title: "  Gatito atigrado  ",
  locationText: "Plaza Roca",
  latitude: -33.1234567,
  longitude: -64.3456789,
  description: "Collar rojo.",
  contactPhone: "358 4123456",
};

function getErrors(values: AlertFormValues) {
  const result = alertFormSchema.safeParse(values);
  if (result.success) return {};
  return Object.fromEntries(
    result.error.issues.map((issue) => [issue.path[0], issue.message]),
  );
}

describe("alertFormSchema", () => {
  it("acepta una alerta completa", () => {
    expect(alertFormSchema.safeParse(VALID).success).toBe(true);
  });

  it("pide la situación, los textos y el punto del mapa", () => {
    const errors = getErrors(DEFAULT_ALERT_FORM_VALUES);
    expect(errors).toMatchObject({
      situation: "Elegí una situación: Perdido, Avistado o Emergencia.",
      title: "El título es obligatorio.",
      locationText: "Indicá la ubicación (calle, barrio o referencia).",
      description: "La descripción es obligatoria.",
      contactPhone: "El teléfono de contacto es obligatorio.",
      latitude: ALERT_POINT_REQUIRED_ERROR,
    });
  });

  it("no acepta textos más largos que los del back", () => {
    expect(getErrors({ ...VALID, title: "a".repeat(101) }).title).toBe(
      "El título no puede superar los 100 caracteres.",
    );
    expect(
      getErrors({ ...VALID, contactPhone: "1".repeat(31) }).contactPhone,
    ).toBe("El teléfono no puede superar los 30 caracteres.");
  });
});

describe("validateAlertPhotoFile", () => {
  it("acepta JPG, PNG y WEBP de hasta 5 MB", () => {
    const photo = new File(["x"], "perro.webp", { type: "image/webp" });
    expect(validateAlertPhotoFile(photo)).toBeNull();
  });

  it("avisa si el formato o el peso no sirven", () => {
    const gif = new File(["x"], "perro.gif", { type: "image/gif" });
    const big = new File([new Uint8Array(IMAGE_MAX_BYTES + 1)], "perro.jpg", {
      type: "image/jpeg",
    });
    expect(validateAlertPhotoFile(gif)).toBe(ALERT_PHOTO_FORMAT_ERROR);
    expect(validateAlertPhotoFile(big)).toBe(ALERT_PHOTO_SIZE_ERROR);
  });
});

describe("buildCreateAlertFormData", () => {
  it("arma los campos del back con los textos recortados y la foto", () => {
    const photo = new File(["x"], "gato.jpg", { type: "image/jpeg" });
    const formData = buildCreateAlertFormData(VALID, photo);
    expect(Object.fromEntries(formData.entries())).toEqual({
      title: "Gatito atigrado",
      situation: "lost",
      species: "cat",
      location_text: "Plaza Roca",
      latitude: "-33.1234567",
      longitude: "-64.3456789",
      description: "Collar rojo.",
      contact_phone: "358 4123456",
      photo,
    });
  });
});
