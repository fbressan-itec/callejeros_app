"use client";

import dynamic from "next/dynamic";
import { useEffect, useState } from "react";

import { LoadingScreen } from "@/components/ui/LoadingScreen";
import { fetchAlertMarkers } from "@/lib/alerts/api";
import { ALERT_MARKER_STYLES } from "@/lib/alerts/map";
import type { AlertMapMarker, AlertSituation } from "@/lib/alerts/types";
import { ApiError } from "@/lib/api/client";
import { ERROR_MESSAGES } from "@/lib/api/errors";

function MapLoading() {
  return <LoadingScreen message="Cargando mapa..." variant="section" />;
}

// Leaflet usa `window`: se carga solo en el navegador
const AlertsMap = dynamic(() => import("@/components/alerts/AlertsMap"), {
  ssr: false,
  loading: MapLoading,
});

const LEGEND: readonly AlertSituation[] = ["lost", "sighted", "emergency"];

type MapFetchResult =
  | { status: "success"; markers: AlertMapMarker[] }
  | { status: "error"; message: string };

export interface AlertsMapSectionProps {
  onOpen: (alertId: number) => void;
}

/** Mapa de alertas abiertas arriba del listado (`alerta.html`). */
export function AlertsMapSection({ onOpen }: AlertsMapSectionProps) {
  const [reloadCount, setReloadCount] = useState(0);
  const [fetched, setFetched] = useState<{
    key: number;
    result: MapFetchResult;
  } | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    fetchAlertMarkers({ signal: controller.signal })
      .then((markers) => {
        if (controller.signal.aborted) return;
        setFetched({
          key: reloadCount,
          result: { status: "success", markers },
        });
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const message =
          error instanceof ApiError ? error.message : ERROR_MESSAGES.unknown;
        setFetched({ key: reloadCount, result: { status: "error", message } });
      });

    return () => controller.abort();
  }, [reloadCount]);

  const result = fetched?.key === reloadCount ? fetched.result : null;

  function renderMap() {
    if (!result) return <MapLoading />;

    if (result.status === "error") {
      return (
        <div
          role="alert"
          className="flex h-full flex-col items-center justify-center gap-1 px-4 text-center"
        >
          <p className="font-display text-base font-bold text-slate-900 dark:text-white">
            No pudimos cargar el mapa
          </p>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            {result.message}
          </p>
          <button
            type="button"
            onClick={() => setReloadCount((prev) => prev + 1)}
            className="mt-2 inline-flex min-h-[44px] items-center justify-center rounded-xl bg-orange-700 px-5 text-xs font-bold text-white shadow-xs transition-all hover:bg-orange-800 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 active:scale-95 dark:focus-visible:ring-offset-slate-800"
          >
            Reintentar
          </button>
        </div>
      );
    }

    return <AlertsMap markers={result.markers} onOpen={onOpen} />;
  }

  return (
    <section
      aria-labelledby="mapa-titulo"
      className="overflow-hidden rounded-3xl border border-slate-200 bg-slate-100 shadow-xl dark:border-slate-800 dark:bg-slate-850"
    >
      <div className="px-4 py-4 text-center">
        <h2
          id="mapa-titulo"
          className="font-display text-base font-bold text-slate-900 sm:text-lg dark:text-white"
        >
          📍 Mapa en Tiempo Real — Río Cuarto
        </h2>
        <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
          Centro, Banda Norte, Alberdi, Castelli, Costanera y Universidad.
        </p>
        <ul
          aria-label="Referencias del mapa"
          className="mt-3 flex flex-wrap justify-center gap-2 text-[11px]"
        >
          {LEGEND.map((situation) => (
            <li
              key={situation}
              className={`rounded-full px-2.5 py-1 font-bold ${ALERT_MARKER_STYLES[situation].className}`}
            >
              {ALERT_MARKER_STYLES[situation].legend}
            </li>
          ))}
        </ul>
        <p className="mt-2 hidden text-xs text-slate-600 dark:text-slate-300 pointer-coarse:block">
          Usá dos dedos para mover el mapa.
        </p>
      </div>
      {/* isolate: las capas de Leaflet no tapan el menú ni la ficha */}
      <div className="relative isolate h-44 w-full bg-slate-200 sm:h-64 dark:bg-slate-800">
        {renderMap()}
      </div>
    </section>
  );
}
