"use client";

import { usePathname } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { AlertCard } from "@/components/alerts/AlertCard";
import { AlertDetailModal } from "@/components/alerts/AlertDetailModal";
import { AlertsMapSection } from "@/components/alerts/AlertsMapSection";
import { BackButton } from "@/components/layout/BackButton";
import { LoadingScreen } from "@/components/ui/LoadingScreen";
import { type AlertListParams, fetchAlerts } from "@/lib/alerts/api";
import type { AlertItem } from "@/lib/alerts/types";
import { ApiError } from "@/lib/api/client";
import { ERROR_MESSAGES } from "@/lib/api/errors";
import { parsePositiveId } from "@/lib/api/ids";
import { getTotalPages, type PaginatedResponse } from "@/lib/api/pagination";

type AlertFilter = "all" | "emergency" | "lost" | "sighted" | "resolved";

const FILTERS: readonly { value: AlertFilter; label: string }[] = [
  { value: "all", label: "Todas" },
  { value: "emergency", label: "🚨 Emergencia" },
  { value: "lost", label: "🔴 Perdidos" },
  { value: "sighted", label: "🟡 Avistados" },
  { value: "resolved", label: "✅ Resueltas" },
];

function getFilterParams(filter: AlertFilter): AlertListParams {
  if (filter === "all") return {};
  if (filter === "resolved") return { status: "resolved" };
  return { situation: filter };
}

const PAGINATION_BUTTON_CLASSES =
  "inline-flex min-h-[44px] items-center justify-center rounded-xl border border-slate-300 bg-white px-4 text-xs font-bold text-slate-700 shadow-xs transition-all hover:bg-slate-100 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 active:scale-95 disabled:pointer-events-none disabled:cursor-not-allowed disabled:opacity-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-750 dark:focus-visible:ring-offset-slate-900";

type AlertsFetchResult =
  | { status: "success"; data: PaginatedResponse<AlertItem> }
  | { status: "error"; message: string };

type AlertsState = { status: "loading" } | AlertsFetchResult;

/**
 * Alerta Callejeros (`alerta.html`). La ficha se abre encima del listado y cambia la dirección
 * a `/alertas/{id}` con `history.pushState` (Next lo refleja en `usePathname`): el "atrás" la
 * cierra y, al recargar o compartir el enlace, se ve la página propia.
 */
export function AlertsView() {
  const pathname = usePathname() || "/alertas";
  const [filter, setFilter] = useState<AlertFilter>("all");
  const [page, setPage] = useState(1);
  const [reloadCount, setReloadCount] = useState(0);
  // Cambia cuando se resuelve una alerta desde la ficha: el mapa se vuelve a armar sin ella
  const [mapVersion, setMapVersion] = useState(0);
  const [fetched, setFetched] = useState<{
    key: string;
    result: AlertsFetchResult;
  } | null>(null);
  const listRef = useRef<HTMLElement | null>(null);

  const openAlertId = parsePositiveId(
    /^\/alertas\/([^/]+)\/?$/.exec(pathname)?.[1] ?? "",
  );
  const requestKey = `${filter}:${page}:${reloadCount}`;

  useEffect(() => {
    const controller = new AbortController();

    fetchAlerts(
      { ...getFilterParams(filter), page },
      { signal: controller.signal },
    )
      .then((data) => {
        if (controller.signal.aborted) return;
        setFetched({ key: requestKey, result: { status: "success", data } });
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const message =
          error instanceof ApiError ? error.message : ERROR_MESSAGES.unknown;
        setFetched({ key: requestKey, result: { status: "error", message } });
      });

    return () => controller.abort();
  }, [filter, page, requestKey]);

  const state: AlertsState =
    fetched?.key === requestKey ? fetched.result : { status: "loading" };

  const handleOpen = useCallback((alertId: number) => {
    window.history.pushState(null, "", `/alertas/${alertId}`);
  }, []);

  const handleClose = useCallback(() => {
    window.history.back();
  }, []);

  const handleResolved = useCallback(() => {
    setReloadCount((prev) => prev + 1);
    setMapVersion((prev) => prev + 1);
  }, []);

  function handleSelectFilter(next: AlertFilter) {
    setFilter(next);
    setPage(1);
  }

  function handleChangePage(next: number) {
    setPage(next);
    listRef.current?.scrollIntoView({ block: "start" });
  }

  function renderList() {
    if (state.status === "loading") {
      return <LoadingScreen message="Cargando alertas..." variant="section" />;
    }

    if (state.status === "error") {
      return (
        <div
          role="alert"
          className="rounded-2xl border border-red-200 bg-red-50/70 p-8 text-center dark:border-red-900/60 dark:bg-red-950/20"
        >
          <p className="font-display text-base font-bold text-slate-900 dark:text-white">
            No pudimos cargar las alertas
          </p>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
            {state.message}
          </p>
          <button
            type="button"
            onClick={() => setReloadCount((prev) => prev + 1)}
            className="mt-4 inline-flex min-h-[44px] items-center justify-center rounded-xl bg-orange-700 px-5 text-xs font-bold text-white shadow-xs transition-all hover:bg-orange-800 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 active:scale-95 dark:focus-visible:ring-offset-slate-900"
          >
            Reintentar
          </button>
        </div>
      );
    }

    const { data } = state;
    const totalPages = getTotalPages(data.count);

    if (data.results.length === 0) {
      return (
        <div className="py-12 text-center">
          <span className="mb-2 block text-3xl" aria-hidden="true">
            🐾
          </span>
          <p className="text-sm font-bold text-slate-800 dark:text-slate-200">
            No hay alertas en esta categoría actualmente.
          </p>
        </div>
      );
    }

    return (
      <>
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {data.results.map((alert) => (
            <AlertCard key={alert.id} alert={alert} onOpen={handleOpen} />
          ))}
        </div>

        {totalPages > 1 ? (
          <nav
            aria-label="Paginación de alertas"
            className="flex flex-wrap items-center justify-center gap-3 border-t border-slate-200 pt-6 dark:border-slate-800"
          >
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => handleChangePage(Math.max(1, page - 1))}
              className={PAGINATION_BUTTON_CLASSES}
            >
              Anterior
            </button>
            <span className="px-2 text-xs font-semibold text-slate-600 dark:text-slate-400">
              Página {page} de {totalPages}
            </span>
            <button
              type="button"
              disabled={!data.next || page >= totalPages}
              onClick={() => handleChangePage(page + 1)}
              className={PAGINATION_BUTTON_CLASSES}
            >
              Siguiente
            </button>
          </nav>
        ) : null}
      </>
    );
  }

  return (
    <main className="mx-auto flex w-full max-w-7xl grow flex-col gap-8 px-4 pt-8 pb-24 sm:px-8 sm:pt-12 lg:px-12 xl:px-16 2xl:max-w-screen-2xl 2xl:px-20">
      <div className="-mb-4">
        <BackButton fallbackHref="/" />
      </div>

      <header className="border-b border-slate-200 pb-6 dark:border-slate-800">
        <div className="flex items-center gap-2">
          <span
            className="h-3 w-3 animate-ping rounded-full bg-red-600 motion-reduce:animate-none"
            aria-hidden="true"
          />
          <span className="text-xs font-extrabold tracking-wider text-red-600 uppercase dark:text-red-400">
            Red de Alerta Comunitaria
          </span>
        </div>
        <h1 className="mt-1 font-display text-2xl font-extrabold text-slate-900 sm:text-4xl dark:text-white">
          Alerta Callejeros Río Cuarto
        </h1>
        <p className="mt-1 max-w-xl text-xs text-slate-600 sm:text-sm dark:text-slate-300">
          Mirá las alertas de la más reciente a la más antigua y ubicalas en el
          mapa.
        </p>
      </header>

      <AlertsMapSection key={mapVersion} onOpen={handleOpen} />

      <section
        id="listado"
        ref={listRef}
        aria-labelledby="listado-titulo"
        className="flex scroll-mt-24 flex-col gap-6 pt-2"
      >
        <div className="flex flex-col justify-between gap-3 border-b border-slate-200 pb-3 lg:flex-row lg:items-center dark:border-slate-800">
          <div>
            <h2
              id="listado-titulo"
              className="font-display text-xl font-extrabold text-slate-900 sm:text-2xl dark:text-white"
            >
              {filter === "resolved"
                ? "Alertas Resueltas en Río Cuarto"
                : "Alertas Activas en Río Cuarto"}
            </h2>
            <p className="text-xs text-slate-600 dark:text-slate-400">
              Ordenadas automáticamente de más recientes a más antiguas
            </p>
          </div>

          <div
            role="group"
            aria-label="Filtrar alertas"
            className="flex flex-wrap items-center gap-1.5 self-start rounded-xl bg-slate-200/80 p-1 text-xs font-semibold dark:bg-slate-800"
          >
            {FILTERS.map(({ value, label }) => (
              <button
                key={value}
                type="button"
                aria-pressed={filter === value}
                onClick={() => handleSelectFilter(value)}
                className={`min-h-[44px] rounded-lg px-3 py-1.5 transition-all focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 active:scale-95 dark:focus-visible:ring-offset-slate-900 ${
                  filter === value
                    ? "bg-red-600 text-white shadow-xs"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-300 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {renderList()}
      </section>

      {openAlertId !== null ? (
        <AlertDetailModal
          key={openAlertId}
          alertId={openAlertId}
          onClose={handleClose}
          onResolved={handleResolved}
        />
      ) : null}
    </main>
  );
}
