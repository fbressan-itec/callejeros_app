"use client";

import { useEffect, useRef, useState } from "react";

import { ResolveAlertDialog } from "@/components/alerts/ResolveAlertDialog";
import { useAuth } from "@/components/auth/AuthProvider";
import type { AlertItem } from "@/lib/alerts/types";

export interface AlertResolveSectionProps {
  alert: AlertItem;
  onResolved: (alert: AlertItem) => void;
}

/**
 * "Marcar como resuelta" en la ficha: lo ve solo quien publicó la alerta mientras está abierta.
 * El permiso lo vuelve a controlar el back.
 */
export function AlertResolveSection({
  alert,
  onResolved,
}: AlertResolveSectionProps) {
  const { user } = useAuth();
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [justResolved, setJustResolved] = useState(false);
  const noticeRef = useRef<HTMLParagraphElement | null>(null);

  useEffect(() => {
    if (justResolved) noticeRef.current?.focus();
  }, [justResolved]);

  const isAuthor = user !== null && user.id === alert.published_by.id;
  if (!isAuthor) return null;

  if (justResolved) {
    return (
      <p
        ref={noticeRef}
        role="status"
        tabIndex={-1}
        className="rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-sm font-semibold text-emerald-800 focus:outline-hidden dark:border-emerald-900/60 dark:bg-emerald-950/30 dark:text-emerald-300"
      >
        ✅ Marcaste tu alerta como resuelta. ¡Gracias por avisar! Ya no aparece
        en el mapa.
      </p>
    );
  }

  if (alert.status !== "open") return null;

  return (
    <div className="space-y-3 rounded-2xl border border-emerald-200 bg-emerald-50/60 p-4 dark:border-emerald-900/60 dark:bg-emerald-950/20">
      <p className="text-sm text-slate-700 dark:text-slate-200">
        <strong className="text-slate-900 dark:text-white">
          ¿Ya apareció o está a salvo?
        </strong>{" "}
        Marcá tu alerta como resuelta para que los vecinos sepan que ya no hace
        falta buscarlo.
      </p>
      <button
        type="button"
        onClick={() => setIsDialogOpen(true)}
        className="flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-bold text-white shadow-xs transition-all hover:bg-emerald-800 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-emerald-500 focus-visible:ring-offset-2 active:scale-95 dark:focus-visible:ring-offset-slate-800"
      >
        ✅ Marcar como resuelta
      </button>

      {isDialogOpen ? (
        <ResolveAlertDialog
          alert={alert}
          kicker="Tu alerta"
          onClose={() => setIsDialogOpen(false)}
          onResolved={(resolved) => {
            setIsDialogOpen(false);
            setJustResolved(true);
            onResolved(resolved);
          }}
        />
      ) : null}
    </div>
  );
}
