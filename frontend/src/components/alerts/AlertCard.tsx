import Link from "next/link";
import type { MouseEvent } from "react";

import { AlertPhoto } from "@/components/alerts/AlertPhoto";
import { CopyPhoneButton } from "@/components/alerts/CopyPhoneButton";
import { getPhoneHref } from "@/lib/alerts/format";
import type { AlertItem } from "@/lib/alerts/types";

export interface AlertCardProps {
  alert: AlertItem;
  onOpen: (alertId: number) => void;
}

/**
 * Tarjeta del listado (`alerta.html`). Tocarla abre la ficha en una ventana; "Llamar" y
 * "Copiar" mantienen su acción. "Ver detalle" es un enlace real: con Ctrl o el botón del
 * medio abre la página propia.
 */
export function AlertCard({ alert, onOpen }: AlertCardProps) {
  function handleCardClick(event: MouseEvent<HTMLElement>) {
    const target = event.target as HTMLElement;
    if (target.closest("a, button")) return;
    onOpen(alert.id);
  }

  function handleLinkClick(event: MouseEvent<HTMLAnchorElement>) {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
      return;
    }
    event.preventDefault();
    onOpen(alert.id);
  }

  return (
    <article
      onClick={handleCardClick}
      className="flex cursor-pointer flex-col justify-between overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-soft transition-all duration-300 hover:-translate-y-1 dark:border-slate-700/80 dark:bg-slate-800 dark:shadow-soft-dark"
    >
      <AlertPhoto
        alert={alert}
        className="h-48 sm:h-52"
        sizes="(min-width: 1280px) 25vw, (min-width: 1024px) 33vw, (min-width: 768px) 50vw, 100vw"
      />

      <div className="flex grow flex-col justify-between gap-3 p-5">
        <div>
          <h3 className="line-clamp-2 font-display text-base font-bold break-words text-slate-900 dark:text-white">
            {alert.title}
          </h3>
          <div className="mt-1 flex items-center gap-1.5 text-xs font-semibold text-red-600 dark:text-red-400">
            <span aria-hidden="true">📍</span>
            <span className="line-clamp-1 break-all">
              {alert.location_text}
            </span>
          </div>
          <p className="mt-2 line-clamp-3 text-xs leading-relaxed break-words text-slate-600 dark:text-slate-300">
            {alert.description}
          </p>
        </div>

        <div className="flex flex-col gap-3">
          {alert.contact_phone ? (
            <div className="flex items-center justify-between gap-2 border-t border-slate-100 pt-3 dark:border-slate-700/80">
              <a
                href={getPhoneHref(alert.contact_phone)}
                className="flex min-h-[44px] flex-1 items-center justify-center gap-1 rounded-xl bg-emerald-700 px-3 py-2 text-center text-xs font-bold text-white shadow-xs transition-all hover:bg-emerald-800 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 active:scale-95 dark:focus-visible:ring-offset-slate-800"
              >
                📞 Llamar
              </a>
              <CopyPhoneButton
                phone={alert.contact_phone}
                className="min-h-[44px] rounded-xl bg-slate-100 px-3 py-2 text-xs font-bold text-slate-700 transition-colors hover:bg-slate-200 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 active:scale-95 dark:bg-slate-700 dark:text-slate-200 dark:hover:bg-slate-600 dark:focus-visible:ring-offset-slate-800"
              />
            </div>
          ) : null}

          <Link
            href={`/alertas/${alert.id}`}
            prefetch={false}
            aria-label={`Ver detalle: ${alert.title}`}
            onClick={handleLinkClick}
            className="flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs font-bold text-red-700 transition-all hover:bg-red-100 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 active:scale-95 dark:border-red-900/60 dark:bg-red-950/30 dark:text-red-400 dark:hover:bg-red-900/40 dark:focus-visible:ring-offset-slate-800"
          >
            Ver detalle
          </Link>
        </div>
      </div>
    </article>
  );
}
