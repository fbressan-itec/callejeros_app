"use client";

import { useEffect } from "react";

import { AlertDetailContent } from "@/components/alerts/AlertDetailContent";
import { useAlertDetail } from "@/components/alerts/useAlertDetail";
import { BackButton } from "@/components/layout/BackButton";
import { parsePositiveId } from "@/lib/api/ids";

/** Página propia de una alerta: se ve al entrar directo por su enlace. */
export function AlertDetailView({ rawId }: { rawId: string }) {
  const { state, retry, replaceAlert } = useAlertDetail(parsePositiveId(rawId));
  const title = state.status === "success" ? state.alert.title : null;

  useEffect(() => {
    if (title) document.title = `${title} — Alerta Callejeros`;
  }, [title]);

  return (
    <main className="mx-auto w-full max-w-lg grow sm:py-8">
      <div className="bg-white sm:overflow-hidden sm:rounded-3xl sm:border sm:border-slate-200 sm:shadow-soft dark:bg-slate-900 sm:dark:border-slate-800">
        <div className="flex items-center gap-3 border-b border-slate-200 px-4 py-3 dark:border-slate-800">
          <BackButton
            fallbackHref="/alertas"
            ariaLabel="Volver al listado de alertas"
            iconOnly
          />
          <h1 className="min-w-0 flex-1 truncate font-display text-base font-bold text-slate-900 dark:text-white">
            {title ?? "Alerta"}
          </h1>
        </div>
        <AlertDetailContent
          state={state}
          onRetry={retry}
          onResolved={replaceAlert}
        />
      </div>
    </main>
  );
}
