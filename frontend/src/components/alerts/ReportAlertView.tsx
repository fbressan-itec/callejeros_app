"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { useAuth } from "@/components/auth/AuthProvider";
import { ReportAlertForm } from "@/components/alerts/ReportAlertForm";
import { BackButton } from "@/components/layout/BackButton";
import { createAlert } from "@/lib/alerts/api";
import {
  type AlertFormValues,
  buildCreateAlertFormData,
} from "@/lib/alerts/form";

/** Aviso final del maquetado: solo lleva al listado, donde la alerta aparece primera. */
function PublishedDialog() {
  const linkRef = useRef<HTMLAnchorElement | null>(null);

  useEffect(() => {
    linkRef.current?.focus();
    document.body.classList.add("overflow-hidden");
    return () => document.body.classList.remove("overflow-hidden");
  }, []);

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="alerta-publicada-titulo"
      aria-describedby="alerta-publicada-texto"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
    >
      <div className="w-full max-w-sm space-y-4 rounded-3xl border border-slate-200 bg-white p-6 text-center shadow-2xl sm:p-8 dark:border-slate-800 dark:bg-slate-900">
        <div
          aria-hidden="true"
          className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-red-100 text-3xl text-red-600 shadow-inner dark:bg-red-950/60"
        >
          🚨
        </div>
        <div>
          <h2
            id="alerta-publicada-titulo"
            className="font-display text-xl font-bold text-slate-900 dark:text-white"
          >
            ¡Alerta Publicada!
          </h2>
          <p
            id="alerta-publicada-texto"
            className="mt-2 text-xs text-slate-600 sm:text-sm dark:text-slate-300"
          >
            Tu reporte ya está activo en el mapa y listado de Alerta Callejeros
            Río Cuarto para coordinar ayuda comunitaria.
          </p>
        </div>
        <Link
          ref={linkRef}
          href="/alertas#listado"
          className="flex min-h-[44px] w-full items-center justify-center rounded-xl bg-red-600 py-3 text-center text-xs font-bold text-white shadow-md transition-all hover:bg-red-700 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 dark:focus-visible:ring-offset-slate-900"
        >
          Ver en el listado de alertas
        </Link>
      </div>
    </div>
  );
}

/** Reportar una alerta (`reportar-alerta.html`); la página exige sesión. */
export function ReportAlertView() {
  const { user } = useAuth();
  const [isPublished, setIsPublished] = useState(false);

  async function handleSubmitAlert(values: AlertFormValues, photo: File) {
    await createAlert(buildCreateAlertFormData(values, photo));
    setIsPublished(true);
  }

  return (
    <main className="mx-auto w-full max-w-3xl grow space-y-6 px-4 py-8 sm:px-8 sm:py-12 xl:max-w-4xl">
      <div className="-mb-2">
        <BackButton fallbackHref="/alertas" />
      </div>

      <div className="border-b border-slate-200 pb-4 dark:border-slate-800">
        <div className="flex items-center gap-2">
          <span
            aria-hidden="true"
            className="h-2.5 w-2.5 animate-ping rounded-full bg-red-600 motion-reduce:animate-none"
          />
          <span className="text-xs font-extrabold tracking-wider text-red-600 uppercase dark:text-red-400">
            Alerta Callejeros Río Cuarto
          </span>
        </div>
        <h1 className="mt-1 font-display text-2xl font-extrabold text-slate-900 sm:text-3xl dark:text-white">
          Publicar Reporte de Mascota
        </h1>
        <p className="mt-1 text-xs text-slate-600 sm:text-sm dark:text-slate-300">
          Completá los datos del animal para que la comunidad y los voluntarios
          en Río Cuarto puedan actuar con rapidez.
        </p>
      </div>

      <ReportAlertForm
        defaultPhone={user?.phone ?? ""}
        onSubmitAlert={handleSubmitAlert}
      />

      {isPublished ? <PublishedDialog /> : null}
    </main>
  );
}
