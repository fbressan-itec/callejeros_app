"use client";

import { type ChangeEvent, useEffect, useRef, useState } from "react";

import { validateAlertPhotoFile } from "@/lib/alerts/form";

export interface AlertPhotoInputProps {
  photo: File | null;
  error: string | null;
  onChange: (photo: File | null, error: string | null) => void;
}

/** Dirección local de la foto para la vista previa; solo se aceptan las `blob:` que crea el navegador. */
function createPreviewUrl(file: File): string | null {
  const url = URL.createObjectURL(file);
  if (url.startsWith("blob:")) return url;
  URL.revokeObjectURL(url);
  return null;
}

/** Zona para sacar o elegir la foto del animal, con vista previa (`reportar-alerta.html`). */
export function AlertPhotoInput({
  photo,
  error,
  onChange,
}: AlertPhotoInputProps) {
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const previewUrlRef = useRef<string | null>(null);

  // La vista previa es una dirección local (blob:): se libera al cambiarla o al salir
  function replacePreview(file: File | null) {
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
    previewUrlRef.current = file ? createPreviewUrl(file) : null;
    setPreviewUrl(previewUrlRef.current);
  }

  useEffect(
    () => () => {
      if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
    },
    [],
  );

  function handleChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    const fileError = validateAlertPhotoFile(file);
    if (fileError) {
      onChange(photo, fileError);
      return;
    }
    replacePreview(file);
    onChange(file, null);
  }

  function handleRemove() {
    replacePreview(null);
    onChange(null, null);
  }

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-1">
        <label
          htmlFor="alert-photo"
          className="block text-xs font-bold tracking-wider text-slate-900 uppercase dark:text-white"
        >
          Foto del Animalito{" "}
          <span className="font-extrabold text-red-600 dark:text-red-400">
            * (Obligatorio)
          </span>
        </label>
        <span className="text-[11px] text-slate-600 dark:text-slate-400">
          JPG, PNG o WEBP (máx. 5MB)
        </span>
      </div>

      <div
        id="alert-photo-dropzone"
        className={`group relative flex min-h-[200px] cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed p-6 text-center transition-all duration-200 focus-within:ring-2 focus-within:ring-orange-500 focus-within:ring-offset-2 sm:p-8 dark:focus-within:ring-offset-slate-800 ${
          error
            ? "border-red-600 bg-red-50/40 dark:border-red-500 dark:bg-slate-850"
            : "border-red-300 bg-red-50/40 hover:border-red-500 dark:border-red-800/80 dark:bg-slate-850 dark:hover:border-red-400"
        }`}
      >
        <input
          id="alert-photo"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={handleChange}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? "alert-photo-error" : undefined}
          className="absolute inset-0 z-20 h-full w-full cursor-pointer opacity-0"
        />

        {photo && previewUrl ? (
          <div className="pointer-events-none relative z-30 w-full space-y-3">
            <div className="relative mx-auto aspect-video max-w-sm overflow-hidden rounded-2xl border border-slate-200 bg-slate-950 shadow-lg dark:border-slate-700">
              {/* eslint-disable-next-line @next/next/no-img-element -- vista previa local (blob:) */}
              <img
                src={previewUrl}
                alt="Vista previa de la foto del animal"
                className="h-full w-full object-cover"
              />
              <button
                type="button"
                onClick={handleRemove}
                aria-label="Quitar foto"
                title="Quitar foto"
                className="pointer-events-auto absolute top-2 right-2 flex h-11 w-11 items-center justify-center rounded-full bg-slate-900/80 text-white transition-colors hover:bg-red-600 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-white"
              >
                ✕
              </button>
            </div>
            <p className="flex flex-wrap items-center justify-center gap-1 text-xs font-bold text-emerald-700 dark:text-emerald-400">
              <span>✓ Foto cargada exitosamente</span>
              <span className="font-normal text-slate-600 dark:text-slate-400">
                (tocá para cambiarla)
              </span>
            </p>
          </div>
        ) : (
          <div className="pointer-events-none space-y-3">
            <div
              aria-hidden="true"
              className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-red-100 text-3xl text-red-600 shadow-inner transition-transform group-hover:scale-110 motion-reduce:transition-none dark:bg-red-950/60"
            >
              📷
            </div>
            <div>
              <p className="font-display text-sm font-bold text-slate-900 dark:text-white">
                Tocá para sacar o elegir una foto
              </p>
              <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
                Una foto clara ayuda a que los vecinos lo reconozcan.
              </p>
            </div>
            <span className="inline-flex min-h-[44px] items-center justify-center rounded-xl bg-red-600 px-5 text-sm font-bold text-white shadow-xs">
              Seleccionar Foto
            </span>
          </div>
        )}
      </div>

      {error ? (
        <p
          id="alert-photo-error"
          role="alert"
          className="text-xs font-semibold text-red-600 dark:text-red-400"
        >
          {error}
        </p>
      ) : null}
    </div>
  );
}
