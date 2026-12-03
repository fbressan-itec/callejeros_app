"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useCallback, useState } from "react";
import { type FieldErrors, useForm, useWatch } from "react-hook-form";

import { AlertLocationPicker } from "@/components/alerts/AlertLocationPicker";
import { AlertPhotoInput } from "@/components/alerts/AlertPhotoInput";
import {
  ALERT_BACKEND_FIELDS,
  ALERT_CONTACT_PHONE_MAX_LENGTH,
  ALERT_DESCRIPTION_MAX_LENGTH,
  ALERT_LOCATION_MAX_LENGTH,
  ALERT_PHOTO_REQUIRED_ERROR,
  ALERT_TITLE_MAX_LENGTH,
  alertFormSchema,
  type AlertFormValues,
  DEFAULT_ALERT_FORM_VALUES,
} from "@/lib/alerts/form";
import type { MapPoint } from "@/lib/alerts/map";
import type { AlertSituation } from "@/lib/alerts/types";
import { ApiError } from "@/lib/api/client";
import { getActionErrorMessage } from "@/lib/api/errors";

/** Orden de los campos en la pantalla, para llevar el foco al primer error. */
const FOCUS_ORDER: (keyof AlertFormValues)[] = [
  "situation",
  "species",
  "title",
  "locationText",
  "latitude",
  "longitude",
  "description",
  "contactPhone",
];

function focusElement(id: string) {
  const element = document.getElementById(id);
  element?.focus();
  element?.scrollIntoView?.({ behavior: "smooth", block: "center" });
}

const LABEL_CLASSES =
  "mb-1.5 block text-xs font-bold tracking-wider text-slate-700 uppercase dark:text-slate-300";

const INPUT_CLASSES =
  "w-full rounded-xl border border-slate-300 bg-slate-50 px-4 py-3 text-base text-slate-900 placeholder:text-slate-500 focus:outline-hidden focus:ring-2 focus:ring-red-500 aria-invalid:border-red-500 dark:border-slate-700 dark:bg-slate-850 dark:text-white dark:placeholder:text-slate-400";

const ERROR_CLASSES =
  "mt-1 text-xs font-semibold text-red-600 dark:text-red-400";

const SITUATION_OPTIONS: readonly {
  value: AlertSituation;
  label: string;
  hint: string;
  className: string;
}[] = [
  {
    value: "lost",
    label: "🔴 Perdido",
    hint: "Busco a mi mascota",
    className:
      "hover:border-red-400 has-checked:border-red-500 has-checked:bg-red-50 dark:has-checked:bg-red-950/30 accent-red-600",
  },
  {
    value: "sighted",
    label: "🟡 Avistado",
    hint: "Vi un animal en la calle",
    className:
      "hover:border-amber-400 has-checked:border-amber-500 has-checked:bg-amber-50 dark:has-checked:bg-amber-950/30 accent-amber-600",
  },
  {
    value: "emergency",
    label: "🚨 Emergencia",
    hint: "Está herido o en peligro",
    className:
      "hover:border-rose-400 has-checked:border-rose-500 has-checked:bg-rose-50 dark:has-checked:bg-rose-950/30 accent-rose-600",
  },
];

function FieldError({ id, message }: { id: string; message?: string }) {
  if (!message) return null;
  return (
    <p id={id} role="alert" className={ERROR_CLASSES}>
      {message}
    </p>
  );
}

export interface ReportAlertFormProps {
  defaultPhone?: string;
  onSubmitAlert: (values: AlertFormValues, photo: File) => Promise<void>;
}

/** Formulario de `reportar-alerta.html`, con el punto en el mapa debajo de la ubicación. */
export function ReportAlertForm({
  defaultPhone = "",
  onSubmitAlert,
}: ReportAlertFormProps) {
  const {
    register,
    handleSubmit,
    control,
    setValue,
    setError,
    setFocus,
    formState: { errors, isSubmitting, isSubmitted },
  } = useForm<AlertFormValues>({
    resolver: zodResolver(alertFormSchema),
    // El foco lo maneja `onInvalidSubmit`, para respetar el orden de la pantalla (la foto va primero)
    shouldFocusError: false,
    defaultValues: { ...DEFAULT_ALERT_FORM_VALUES, contactPhone: defaultPhone },
  });

  const [photo, setPhoto] = useState<File | null>(null);
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [generalError, setGeneralError] = useState<string | null>(null);

  const latitude = useWatch({ control, name: "latitude" });
  const longitude = useWatch({ control, name: "longitude" });
  const point =
    latitude !== null && longitude !== null ? { latitude, longitude } : null;

  const handlePointChange = useCallback(
    (next: MapPoint) => {
      const options = { shouldDirty: true, shouldValidate: isSubmitted };
      setValue("latitude", next.latitude, options);
      setValue("longitude", next.longitude, options);
    },
    [setValue, isSubmitted],
  );

  function handlePhotoChange(next: File | null, error: string | null) {
    setPhoto(next);
    setPhotoError(error);
  }

  // La foto se revisa primero: el aviso aparece aunque falte otro dato (como el maquetado)
  function checkPhoto(): File | null {
    if (photo) return photo;
    setPhotoError(ALERT_PHOTO_REQUIRED_ERROR);
    focusElement("alert-photo");
    return null;
  }

  async function onValidSubmit(values: AlertFormValues) {
    setGeneralError(null);
    const selectedPhoto = checkPhoto();
    if (!selectedPhoto) return;

    try {
      await onSubmitAlert(values, selectedPhoto);
    } catch (error: unknown) {
      const inlineFields: string[] = [];
      if (error instanceof ApiError) {
        for (const [field, messages] of Object.entries(error.fieldErrors)) {
          const [message] = messages;
          if (!message) continue;
          if (field === "photo") {
            setPhotoError(message);
            inlineFields.push(field);
            continue;
          }
          const formField = ALERT_BACKEND_FIELDS[field];
          if (formField) {
            setError(formField, { type: "server", message });
            inlineFields.push(field);
          }
        }
        const allInline =
          Object.keys(error.fieldErrors).length > 0 &&
          Object.keys(error.fieldErrors).every((field) =>
            inlineFields.includes(field),
          );
        if (allInline) return;
      }
      setGeneralError(getActionErrorMessage(error, inlineFields));
    }
  }

  function onInvalidSubmit(fieldErrors: FieldErrors<AlertFormValues>) {
    if (!photo) {
      checkPhoto();
      return;
    }
    const firstField = FOCUS_ORDER.find((field) => fieldErrors[field]);
    if (firstField === "latitude" || firstField === "longitude") {
      focusElement("alert-point-locate");
    } else if (firstField) {
      setFocus(firstField);
    }
  }

  const pointError = errors.latitude?.message ?? errors.longitude?.message;

  return (
    <form
      onSubmit={handleSubmit(onValidSubmit, onInvalidSubmit)}
      noValidate
      className="space-y-6 rounded-3xl border border-slate-200 bg-white p-6 shadow-soft sm:p-8 dark:border-slate-700 dark:bg-slate-800 dark:shadow-soft-dark"
    >
      {generalError ? (
        <div
          role="alert"
          className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-semibold text-red-700 dark:border-red-900/60 dark:bg-red-950/40 dark:text-red-300"
        >
          {generalError}
        </div>
      ) : null}

      <AlertPhotoInput
        photo={photo}
        error={photoError}
        onChange={handlePhotoChange}
      />

      <fieldset
        className="pt-2"
        aria-describedby={
          errors.situation ? "alert-situation-error" : undefined
        }
      >
        <legend className={LABEL_CLASSES}>Tipo de Situación *</legend>
        <div className="space-y-2">
          {SITUATION_OPTIONS.map((option) => (
            <label
              key={option.value}
              className={`flex min-h-[56px] cursor-pointer items-center gap-3 rounded-xl border-2 border-slate-200 bg-white px-3.5 py-2.5 transition-colors focus-within:ring-2 focus-within:ring-orange-500 dark:border-slate-700 dark:bg-slate-800 ${option.className}`}
            >
              <input
                type="radio"
                value={option.value}
                className="h-5 w-5 shrink-0"
                {...register("situation")}
              />
              <span className="min-w-0 flex-1">
                <span className="block text-sm font-bold text-slate-900 dark:text-white">
                  {option.label}
                </span>
                <span className="block text-xs text-slate-600 dark:text-slate-400">
                  {option.hint}
                </span>
              </span>
            </label>
          ))}
        </div>
        <FieldError
          id="alert-situation-error"
          message={errors.situation?.message}
        />
      </fieldset>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="alert-species" className={LABEL_CLASSES}>
            Especie *
          </label>
          <select
            id="alert-species"
            className={INPUT_CLASSES}
            {...register("species")}
          >
            <option value="dog">🐶 Perro</option>
            <option value="cat">🐱 Gato</option>
            <option value="other">🐾 Otro animal</option>
          </select>
        </div>
      </div>

      <div>
        <label htmlFor="alert-title" className={LABEL_CLASSES}>
          Título del Reporte o Nombre del Animal *
        </label>
        <input
          id="alert-title"
          type="text"
          maxLength={ALERT_TITLE_MAX_LENGTH}
          placeholder="Ej: Perrito mestizo marrón con collar azul, responde a 'Toby'"
          aria-invalid={Boolean(errors.title)}
          aria-describedby={errors.title ? "alert-title-error" : undefined}
          className={INPUT_CLASSES}
          {...register("title")}
        />
        <FieldError id="alert-title-error" message={errors.title?.message} />
      </div>

      <div>
        <label htmlFor="alert-location" className={LABEL_CLASSES}>
          Ubicación en Río Cuarto (Calle, Barrio o Referencia) *
        </label>
        <div className="relative">
          <span
            aria-hidden="true"
            className="pointer-events-none absolute top-3.5 left-3.5 text-slate-500"
          >
            📍
          </span>
          <input
            id="alert-location"
            type="text"
            maxLength={ALERT_LOCATION_MAX_LENGTH}
            placeholder="Ej: Plaza Roca, esquina San Martín y Constitución (Centro)"
            aria-invalid={Boolean(errors.locationText)}
            aria-describedby={
              errors.locationText ? "alert-location-error" : undefined
            }
            className={`${INPUT_CLASSES} pl-10`}
            {...register("locationText")}
          />
        </div>
        <FieldError
          id="alert-location-error"
          message={errors.locationText?.message}
        />
        <AlertLocationPicker
          value={point}
          onChange={handlePointChange}
          error={pointError}
        />
      </div>

      <div>
        <label htmlFor="alert-description" className={LABEL_CLASSES}>
          Descripción y Señas Particulares *
        </label>
        <textarea
          id="alert-description"
          rows={3}
          maxLength={ALERT_DESCRIPTION_MAX_LENGTH}
          placeholder="Detallá tamaño, si renguea, si está asustado, collar o características que faciliten su identificación rápida..."
          aria-invalid={Boolean(errors.description)}
          aria-describedby={
            errors.description ? "alert-description-error" : undefined
          }
          className={INPUT_CLASSES}
          {...register("description")}
        />
        <FieldError
          id="alert-description-error"
          message={errors.description?.message}
        />
      </div>

      <div>
        <label htmlFor="alert-contact" className={LABEL_CLASSES}>
          WhatsApp / Teléfono de Contacto Inmediato *
        </label>
        <div className="relative">
          <span
            aria-hidden="true"
            className="pointer-events-none absolute top-3.5 left-3.5 text-slate-500"
          >
            📱
          </span>
          <input
            id="alert-contact"
            type="tel"
            autoComplete="tel"
            maxLength={ALERT_CONTACT_PHONE_MAX_LENGTH}
            placeholder="358 1234567"
            aria-invalid={Boolean(errors.contactPhone)}
            aria-describedby={
              errors.contactPhone
                ? "alert-contact-hint alert-contact-error"
                : "alert-contact-hint"
            }
            className={`${INPUT_CLASSES} pl-10`}
            {...register("contactPhone")}
          />
        </div>
        <p
          id="alert-contact-hint"
          className="mt-1 text-[11px] text-slate-600 dark:text-slate-400"
        >
          Este número se muestra en la alerta para que los vecinos te puedan
          llamar o escribir.
        </p>
        <FieldError
          id="alert-contact-error"
          message={errors.contactPhone?.message}
        />
      </div>

      <div className="flex flex-col gap-3 border-t border-slate-100 pt-4 sm:flex-row dark:border-slate-700">
        <button
          type="submit"
          disabled={isSubmitting}
          className="flex min-h-[44px] flex-1 items-center justify-center gap-2 rounded-xl bg-red-600 px-6 py-3.5 font-display text-sm font-bold text-white shadow-lg shadow-red-600/30 transition-all hover:bg-red-700 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 active:scale-95 disabled:pointer-events-none disabled:cursor-not-allowed disabled:opacity-60 dark:focus-visible:ring-offset-slate-800"
        >
          {isSubmitting ? "Publicando..." : "🚨 Publicar Alerta Inmediatamente"}
        </button>
        <Link
          href="/alertas"
          className="flex min-h-[44px] items-center justify-center rounded-xl px-6 py-3.5 text-center text-xs font-bold text-slate-600 transition-colors hover:bg-slate-100 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 dark:text-slate-300 dark:hover:bg-slate-750 dark:focus-visible:ring-offset-slate-800"
        >
          Cancelar
        </Link>
      </div>
    </form>
  );
}
