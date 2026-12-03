"use client";

import { useEffect, useState } from "react";

import {
  ActionDialog,
  DIALOG_SECONDARY_BUTTON_CLASSES,
  DialogError,
} from "@/components/ui/ActionDialog";
import { resolveAlert } from "@/lib/alerts/api";
import type { AlertItem } from "@/lib/alerts/types";
import { getActionErrorMessage } from "@/lib/api/errors";

const CANCEL_BUTTON_ID = "resolve-alert-cancel";

export interface ResolveAlertDialogProps {
  alert: Pick<AlertItem, "id" | "title">;
  /** "Alerta de la comunidad" en el panel; "Tu alerta" en la ficha. */
  kicker: string;
  kickerTone?: "orange" | "violet";
  onClose: () => void;
  onResolved: (alert: AlertItem) => void;
  /** Avisa que falló (la lista puede haber cambiado: se vuelve a pedir al cerrar). */
  onFailed?: () => void;
}

/** Confirmación para marcar una alerta como resuelta: avisa que no se puede deshacer. */
export function ResolveAlertDialog({
  alert,
  kicker,
  kickerTone = "orange",
  onClose,
  onResolved,
  onFailed,
}: ResolveAlertDialogProps) {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // El foco arranca en "Cancelar": confirmar tiene que ser una decisión explícita
  useEffect(() => {
    document.getElementById(CANCEL_BUTTON_ID)?.focus();
  }, []);

  async function handleConfirm() {
    setError(null);
    setIsSubmitting(true);
    try {
      onResolved(await resolveAlert(alert.id));
    } catch (caught) {
      setError(getActionErrorMessage(caught));
      onFailed?.();
      setIsSubmitting(false);
    }
  }

  return (
    <ActionDialog
      kicker={kicker}
      kickerTone={kickerTone}
      autoFocusClose={false}
      title="Marcar como resuelta"
      isBusy={isSubmitting}
      onClose={onClose}
    >
      <div className="flex flex-col gap-4">
        <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-200">
          ¿Marcar como resuelta la alerta <strong>{alert.title}</strong>? Sale
          del mapa y del listado de abiertas, y sus datos quedan como historial.{" "}
          <strong>No se puede deshacer.</strong>
        </p>
        <DialogError message={error} />
        <div className="flex gap-3 pt-1">
          <button
            id={CANCEL_BUTTON_ID}
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
            className={DIALOG_SECONDARY_BUTTON_CLASSES}
          >
            Cancelar
          </button>
          <button
            type="button"
            onClick={() => void handleConfirm()}
            disabled={isSubmitting}
            className="min-h-[44px] flex-1 rounded-xl bg-emerald-700 py-3 text-sm font-bold text-white shadow-md transition-all hover:bg-emerald-800 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-emerald-500 focus-visible:ring-offset-2 active:scale-95 disabled:pointer-events-none disabled:opacity-60 dark:focus-visible:ring-offset-slate-900"
          >
            {isSubmitting ? "Marcando…" : "Marcar como resuelta"}
          </button>
        </div>
      </div>
    </ActionDialog>
  );
}
