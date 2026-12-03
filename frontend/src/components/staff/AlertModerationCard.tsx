import Image from "next/image";
import Link from "next/link";
import type { ReactNode } from "react";

import { RoleBadge } from "@/components/users/RoleBadge";
import { buildTelHref, formatAdoptionRequestDate } from "@/lib/adoptions/api";
import { ALERT_SITUATION_BADGES, formatTimeAgo } from "@/lib/alerts/format";
import { getFullName } from "@/lib/alerts/moderation";
import type { AlertModerationItem } from "@/lib/alerts/types";
import { resolveMediaUrl } from "@/lib/api/media";

const TERM_CLASSES = "text-xs font-semibold text-slate-500 dark:text-slate-400";
const VALUE_CLASSES = "font-bold text-slate-800 dark:text-slate-100";

function getStatusLabel(alert: AlertModerationItem): string {
  if (alert.is_hidden) return "Alerta oculta";
  return alert.status === "resolved" ? "Alerta resuelta" : "Alerta abierta";
}

export interface AlertModerationCardProps {
  alert: AlertModerationItem;
  /** Botones para ocultar o marcar como resuelta (si todavía se puede). */
  children?: ReactNode;
}

/** Alerta vista desde el panel de Staff: lo que hace falta para moderarla. */
export function AlertModerationCard({
  alert,
  children,
}: AlertModerationCardProps) {
  const badge = ALERT_SITUATION_BADGES[alert.situation];
  const phone = alert.contact_phone?.trim() ?? "";
  const titleId = `alerta-${alert.id}-titulo`;

  return (
    <article
      aria-labelledby={titleId}
      className="flex flex-col gap-4 rounded-3xl border border-slate-200 bg-white p-5 shadow-soft dark:border-slate-700 dark:bg-slate-800"
    >
      <div className="flex items-center gap-4">
        <div className="relative h-16 w-16 shrink-0 overflow-hidden rounded-2xl bg-slate-900">
          <Image
            src={resolveMediaUrl(alert.photo)}
            alt={`Foto de la alerta ${alert.title}`}
            fill
            unoptimized
            sizes="64px"
            className="object-cover"
          />
        </div>
        <div className="min-w-0">
          <span className="block text-[11px] font-bold tracking-wider text-slate-500 uppercase dark:text-slate-400">
            {getStatusLabel(alert)}
          </span>
          <h2
            id={titleId}
            className="font-display text-lg leading-snug font-bold break-words text-slate-900 dark:text-white"
          >
            {alert.title}
          </h2>
          <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
            <span
              className={`rounded-md px-2 py-0.5 text-[11px] font-bold ${badge.className}`}
            >
              {badge.label}
            </span>
            <span>{formatTimeAgo(alert.created_at)}</span>
          </div>
        </div>
      </div>

      <div className="space-y-1.5">
        <p className="flex items-start gap-1.5 text-sm font-semibold text-red-600 dark:text-red-400">
          <span aria-hidden="true">📍</span>
          <span className="min-w-0 break-words">{alert.location_text}</span>
        </p>
        <p className="line-clamp-3 text-sm leading-relaxed break-words whitespace-pre-line text-slate-700 dark:text-slate-300">
          {alert.description}
        </p>
      </div>

      <dl className="grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
        <div className="sm:col-span-2">
          <dt className={TERM_CLASSES}>Publicada por</dt>
          <dd className={`flex flex-wrap items-center gap-2 ${VALUE_CLASSES}`}>
            {getFullName(alert.published_by)}
            <RoleBadge role={alert.published_by.role.code} />
            {alert.author_is_active ? null : (
              <span className="text-xs font-semibold text-amber-700 dark:text-amber-400">
                (cuenta desactivada: no se ve en lo público)
              </span>
            )}
          </dd>
        </div>
        <div>
          <dt className={TERM_CLASSES}>Teléfono de contacto</dt>
          <dd className={VALUE_CLASSES}>
            {phone ? (
              <a
                href={buildTelHref(phone)}
                className="inline-flex min-h-[44px] items-center rounded-sm font-mono text-orange-700 underline underline-offset-2 hover:text-orange-800 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 dark:text-orange-400"
              >
                {phone}
              </a>
            ) : (
              "—"
            )}
          </dd>
        </div>
        <div>
          <dt className={TERM_CLASSES}>Publicada el</dt>
          <dd className={VALUE_CLASSES}>
            {formatAdoptionRequestDate(alert.created_at)}
          </dd>
        </div>
        {alert.status === "resolved" ? (
          <div className="sm:col-span-2">
            <dt className={TERM_CLASSES}>Resuelta</dt>
            <dd className={VALUE_CLASSES}>
              {alert.resolved_at
                ? `El ${formatAdoptionRequestDate(alert.resolved_at)}`
                : "Sí"}
              {alert.resolved_by
                ? `, por ${getFullName(alert.resolved_by)}`
                : null}
            </dd>
          </div>
        ) : null}
      </dl>

      {alert.is_hidden ? (
        <div className="rounded-2xl border border-red-200 bg-red-50/70 p-4 text-sm dark:border-red-900/60 dark:bg-red-950/20">
          <p className="font-bold text-red-800 dark:text-red-300">
            🚫 Oculta
            {alert.hidden_at
              ? ` el ${formatAdoptionRequestDate(alert.hidden_at)}`
              : ""}
            {alert.hidden_by ? ` por ${getFullName(alert.hidden_by)}` : ""}
          </p>
          <p className="mt-1 break-words text-slate-700 dark:text-slate-300">
            <span className="font-semibold">Motivo:</span>{" "}
            {alert.hidden_reason || "—"}
          </p>
        </div>
      ) : null}

      <Link
        href={`/alertas/${alert.id}`}
        className="inline-flex min-h-[44px] items-center self-start rounded-sm text-sm font-bold text-orange-700 underline underline-offset-2 hover:text-orange-800 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 dark:text-orange-400"
      >
        Ver la ficha de la alerta
      </Link>

      {children}
    </article>
  );
}
