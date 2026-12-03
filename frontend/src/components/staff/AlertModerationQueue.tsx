"use client";

import { useState } from "react";

import { ResolveAlertDialog } from "@/components/alerts/ResolveAlertDialog";
import { AlertModerationCard } from "@/components/staff/AlertModerationCard";
import { HideAlertModal } from "@/components/staff/HideAlertModal";
import {
  ReviewActions,
  ReviewQueueView,
} from "@/components/staff/ReviewQueueView";
import {
  type ReviewQueueFetcher,
  useReviewQueue,
} from "@/components/staff/useReviewQueue";
import {
  ALERT_MODERATION_FILTERS,
  type AlertModerationFilter,
  fetchAlertModerationQueue,
} from "@/lib/alerts/moderation";
import type { AlertModerationItem } from "@/lib/alerts/types";

const FILTER_ORDER: readonly AlertModerationFilter[] = [
  "open",
  "resolved",
  "hidden",
];

/** Un pedido por filtro, fijo (`useReviewQueue` necesita una función estable). */
const FETCHERS = Object.fromEntries(
  FILTER_ORDER.map((filter) => [
    filter,
    ((options) =>
      fetchAlertModerationQueue(
        filter,
        options,
      )) satisfies ReviewQueueFetcher<AlertModerationItem>,
  ]),
) as Record<AlertModerationFilter, ReviewQueueFetcher<AlertModerationItem>>;

const FILTER_TEXTS: Record<
  AlertModerationFilter,
  {
    emptyTitle: string;
    emptyText: string;
    summary: (count: number) => string;
  }
> = {
  open: {
    emptyTitle: "No hay alertas abiertas.",
    emptyText: "Cuando alguien publique una alerta, aparece acá.",
    summary: (count) =>
      count === 1 ? "1 alerta abierta" : `${count} alertas abiertas`,
  },
  resolved: {
    emptyTitle: "No hay alertas resueltas.",
    emptyText: "Las alertas que se marquen como resueltas aparecen acá.",
    summary: (count) =>
      count === 1 ? "1 alerta resuelta" : `${count} alertas resueltas`,
  },
  hidden: {
    emptyTitle: "No hay alertas ocultas.",
    emptyText: "Las alertas que oculte Staff aparecen acá, con su motivo.",
    summary: (count) =>
      count === 1 ? "1 alerta oculta" : `${count} alertas ocultas`,
  },
};

type PendingAction = { action: "hide" | "resolve"; alert: AlertModerationItem };

function AlertModerationList({ filter }: { filter: AlertModerationFilter }) {
  const queue = useReviewQueue(FETCHERS[filter]);
  const [pending, setPending] = useState<PendingAction | null>(null);
  const texts = FILTER_TEXTS[filter];

  function start(action: PendingAction["action"], alert: AlertModerationItem) {
    queue.setNotice(null);
    setPending({ action, alert });
  }

  function handleClose() {
    setPending(null);
    queue.reloadIfStale();
  }

  function handleDone(message: string) {
    setPending(null);
    queue.completeReview(message);
  }

  return (
    <>
      <ReviewQueueView
        queue={queue}
        loadingMessage="Cargando alertas..."
        errorTitle="No pudimos cargar las alertas"
        emptyTitle={texts.emptyTitle}
        emptyText={texts.emptyText}
        summary={(count) =>
          `${texts.summary(count)} · de la más reciente a la más antigua`
        }
        paginationLabel="Paginación de alertas"
        getKey={(alert) => alert.id}
        renderItem={(alert) => (
          <AlertModerationCard alert={alert}>
            {alert.is_hidden ? null : alert.status === "open" ? (
              <ReviewActions
                rejectLabel="Ocultar"
                approveLabel="Marcar como resuelta"
                onReject={() => start("hide", alert)}
                onApprove={() => start("resolve", alert)}
              />
            ) : (
              <button
                type="button"
                onClick={() => start("hide", alert)}
                className="min-h-[44px] rounded-xl border border-red-200 bg-red-50 px-4 text-sm font-bold text-red-700 transition-all hover:bg-red-100 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-red-500 focus-visible:ring-offset-2 active:scale-95 dark:border-red-900/60 dark:bg-red-950/30 dark:text-red-300 dark:hover:bg-red-900/40 dark:focus-visible:ring-offset-slate-800"
              >
                Ocultar
              </button>
            )}
          </AlertModerationCard>
        )}
      />

      {pending?.action === "hide" ? (
        <HideAlertModal
          alert={pending.alert}
          onClose={handleClose}
          onFailed={queue.markStale}
          onHidden={(alert) =>
            handleDone(
              `🚫 Ocultaste la alerta "${alert.title}". Quien la publicó ve el motivo en "Mis alertas".`,
            )
          }
        />
      ) : null}

      {pending?.action === "resolve" ? (
        <ResolveAlertDialog
          alert={pending.alert}
          kicker="Alerta de la comunidad"
          kickerTone="violet"
          onClose={handleClose}
          onFailed={queue.markStale}
          onResolved={(alert) =>
            handleDone(
              `✅ Marcaste como resuelta la alerta "${alert.title}". Ya no aparece en el mapa.`,
            )
          }
        />
      ) : null}
    </>
  );
}

/** Pestaña de alertas del panel de Staff: abiertas, resueltas y ocultas, por separado. */
export function AlertModerationQueue() {
  const [filter, setFilter] = useState<AlertModerationFilter>("open");

  return (
    <div className="flex flex-col gap-4">
      <div
        role="group"
        aria-label="Filtrar alertas"
        className="flex flex-wrap items-center gap-1.5 self-start rounded-xl bg-slate-200/80 p-1 text-xs font-semibold dark:bg-slate-800"
      >
        {FILTER_ORDER.map((value) => (
          <button
            key={value}
            type="button"
            aria-pressed={filter === value}
            onClick={() => setFilter(value)}
            className={`min-h-[44px] rounded-lg px-3 py-1.5 transition-all focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 active:scale-95 dark:focus-visible:ring-offset-slate-900 ${
              filter === value
                ? "bg-red-600 text-white shadow-xs"
                : "bg-slate-100 text-slate-700 hover:bg-slate-300 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
            }`}
          >
            {ALERT_MODERATION_FILTERS[value].label}
          </button>
        ))}
      </div>

      <AlertModerationList key={filter} filter={filter} />
    </div>
  );
}
