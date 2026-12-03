"use client";

import { type KeyboardEvent, useEffect, useRef } from "react";

import { AlertDetailContent } from "@/components/alerts/AlertDetailContent";
import { useAlertDetail } from "@/components/alerts/useAlertDetail";
import type { AlertItem } from "@/lib/alerts/types";

/** `true` si el foco está en otro diálogo abierto encima de este (por ejemplo, una confirmación). */
function isInNestedDialog(root: HTMLElement | null): boolean {
  const active = document.activeElement;
  const dialog =
    active instanceof HTMLElement ? active.closest('[role="dialog"]') : null;
  return dialog !== null && dialog !== root;
}

export interface AlertDetailModalProps {
  alertId: number;
  onClose: () => void;
  /** Quien la publicó la marcó como resuelta: el listado se vuelve a pedir. */
  onResolved?: (alert: AlertItem) => void;
}

/** Ficha sobre el listado (pantalla completa en el celular), como en `alerta.html`. */
export function AlertDetailModal({
  alertId,
  onClose,
  onResolved,
}: AlertDetailModalProps) {
  const { state, retry, replaceAlert } = useAlertDetail(alertId);
  const rootRef = useRef<HTMLDivElement | null>(null);
  const panelRef = useRef<HTMLDivElement | null>(null);
  const closeButtonRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    const opener = document.activeElement;
    closeButtonRef.current?.focus();
    document.body.classList.add("overflow-hidden");
    return () => {
      document.body.classList.remove("overflow-hidden");
      if (opener instanceof HTMLElement && opener.isConnected) {
        opener.focus({ preventScroll: true });
      }
    };
  }, []);

  useEffect(() => {
    function handleEscape(event: globalThis.KeyboardEvent) {
      // Escape cierra solo el diálogo de más arriba
      if (event.key === "Escape" && !isInNestedDialog(rootRef.current)) {
        onClose();
      }
    }
    document.addEventListener("keydown", handleEscape);
    return () => document.removeEventListener("keydown", handleEscape);
  }, [onClose]);

  // Tab da la vuelta dentro de la ventana: el listado de atrás no recibe el foco
  function handleTab(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key !== "Tab" || isInNestedDialog(rootRef.current)) return;
    const focusable =
      panelRef.current?.querySelectorAll<HTMLElement>("a[href], button");
    const first = focusable?.[0];
    const last = focusable?.[focusable.length - 1];
    if (!first || !last) return;
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  return (
    <div
      ref={rootRef}
      role="dialog"
      aria-modal="true"
      aria-labelledby="alerta-detalle-titulo"
      onKeyDown={handleTab}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
      className="fixed inset-0 z-50 flex items-stretch justify-center bg-slate-900/60 backdrop-blur-xs sm:items-center sm:p-4"
    >
      <div
        ref={panelRef}
        className="h-full w-full overflow-x-hidden overflow-y-auto border-slate-200 bg-white shadow-2xl sm:h-auto sm:max-h-[90vh] sm:max-w-lg sm:rounded-3xl sm:border dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="sticky top-0 z-10 flex items-center gap-3 border-b border-slate-200 bg-white/95 px-4 py-3 backdrop-blur-md dark:border-slate-800 dark:bg-slate-900/95">
          <button
            ref={closeButtonRef}
            type="button"
            onClick={onClose}
            aria-label="Volver al listado de alertas"
            className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-xl bg-slate-100 text-slate-700 transition-all hover:bg-slate-200 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 active:scale-95 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
          >
            <svg
              className="h-5 w-5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="2.5"
                d="M15 19l-7-7 7-7"
              />
            </svg>
          </button>
          <p
            id="alerta-detalle-titulo"
            className="min-w-0 flex-1 truncate font-display text-base font-bold text-slate-900 dark:text-white"
          >
            {state.status === "success" ? state.alert.title : "Alerta"}
          </p>
        </div>
        <AlertDetailContent
          state={state}
          onRetry={retry}
          onResolved={(alert) => {
            replaceAlert(alert);
            onResolved?.(alert);
          }}
        />
      </div>
    </div>
  );
}
