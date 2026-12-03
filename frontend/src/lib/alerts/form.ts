import { z } from "zod";

import { validateImageFile } from "@/lib/api/images";
import type { AlertSituation, AlertSpecies } from "@/lib/alerts/types";

/** Largos máximos del back (`apps/alerts/models.py`). */
export const ALERT_TITLE_MAX_LENGTH = 100;
export const ALERT_LOCATION_MAX_LENGTH = 150;
export const ALERT_DESCRIPTION_MAX_LENGTH = 500;
export const ALERT_CONTACT_PHONE_MAX_LENGTH = 30;

/** Mismos textos que el back y el maquetado (`reportar-alerta.html`). */
export const ALERT_PHOTO_REQUIRED_ERROR =
  "Subí una foto del animal: es obligatoria para que los vecinos lo puedan reconocer.";
export const ALERT_PHOTO_SIZE_ERROR =
  "La foto pesa más de 5 MB. Elegí otra o sacala con menos calidad.";
export const ALERT_PHOTO_FORMAT_ERROR =
  "Formato de imagen no permitido. Usá JPG, PNG o WEBP.";
export const ALERT_POINT_REQUIRED_ERROR =
  'Marcá el punto en el mapa o usá "mi ubicación".';

export function validateAlertPhotoFile(file: File): string | null {
  return validateImageFile(file, {
    format: ALERT_PHOTO_FORMAT_ERROR,
    size: ALERT_PHOTO_SIZE_ERROR,
  });
}

function requiredText(maxLength: number, requiredError: string, label: string) {
  return z
    .string()
    .trim()
    .min(1, requiredError)
    .max(maxLength, `${label} no puede superar los ${maxLength} caracteres.`);
}

export const alertFormSchema = z.object({
  situation: z.custom<AlertSituation | "">(
    (value) => value === "lost" || value === "sighted" || value === "emergency",
    { message: "Elegí una situación: Perdido, Avistado o Emergencia." },
  ),
  species: z.enum(["dog", "cat", "other"]),
  title: requiredText(
    ALERT_TITLE_MAX_LENGTH,
    "El título es obligatorio.",
    "El título",
  ),
  locationText: requiredText(
    ALERT_LOCATION_MAX_LENGTH,
    "Indicá la ubicación (calle, barrio o referencia).",
    "La ubicación",
  ),
  // El punto se pide en una sola clave para mostrar un único aviso junto al mapa
  latitude: z
    .number()
    .nullable()
    .refine((value) => value !== null, ALERT_POINT_REQUIRED_ERROR),
  longitude: z.number().nullable(),
  description: requiredText(
    ALERT_DESCRIPTION_MAX_LENGTH,
    "La descripción es obligatoria.",
    "La descripción",
  ),
  contactPhone: requiredText(
    ALERT_CONTACT_PHONE_MAX_LENGTH,
    "El teléfono de contacto es obligatorio.",
    "El teléfono",
  ),
});

export interface AlertFormValues {
  situation: AlertSituation | "";
  species: AlertSpecies;
  title: string;
  locationText: string;
  latitude: number | null;
  longitude: number | null;
  description: string;
  contactPhone: string;
}

/** Sin situación marcada: quien publica la elige a propósito (como el maquetado). */
export const DEFAULT_ALERT_FORM_VALUES: AlertFormValues = {
  situation: "",
  species: "dog",
  title: "",
  locationText: "",
  latitude: null,
  longitude: null,
  description: "",
  contactPhone: "",
};

/** Campo del back → campo del formulario, para mostrar sus errores al lado. */
export const ALERT_BACKEND_FIELDS: Record<string, keyof AlertFormValues> = {
  situation: "situation",
  species: "species",
  title: "title",
  location_text: "locationText",
  latitude: "latitude",
  longitude: "longitude",
  description: "description",
  contact_phone: "contactPhone",
};

/** Arma el `multipart/form-data` de `POST /api/alerts/`. */
export function buildCreateAlertFormData(
  values: AlertFormValues,
  photo: File,
): FormData {
  const formData = new FormData();
  formData.append("title", values.title.trim());
  formData.append("situation", values.situation);
  formData.append("species", values.species);
  formData.append("location_text", values.locationText.trim());
  formData.append("latitude", String(values.latitude));
  formData.append("longitude", String(values.longitude));
  formData.append("description", values.description.trim());
  formData.append("contact_phone", values.contactPhone.trim());
  formData.append("photo", photo);
  return formData;
}
