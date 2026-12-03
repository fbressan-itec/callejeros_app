import Image from "next/image";

import { ALERT_SITUATION_BADGES, formatTimeAgo } from "@/lib/alerts/format";
import type { AlertItem } from "@/lib/alerts/types";
import { resolveMediaUrl } from "@/lib/api/media";

/** Foto con la situación, el estado "Resuelta" y el tiempo publicado (tarjeta y ficha). */
export function AlertPhoto({
  alert,
  className,
  sizes,
}: {
  alert: AlertItem;
  className: string;
  sizes: string;
}) {
  const badge = ALERT_SITUATION_BADGES[alert.situation];

  return (
    <div
      className={`relative w-full overflow-hidden bg-slate-900 ${className}`}
    >
      <Image
        src={resolveMediaUrl(alert.photo)}
        alt={alert.title}
        fill
        unoptimized
        sizes={sizes}
        className="object-cover"
      />
      <div className="absolute top-3 left-3 flex flex-col items-start gap-1.5">
        <span
          className={`rounded-md px-2.5 py-1 text-xs font-bold shadow-md ${badge.className}`}
        >
          {badge.label}
        </span>
        {alert.status === "resolved" ? (
          <span className="rounded-md bg-emerald-700 px-2.5 py-1 text-xs font-bold text-white shadow-md">
            Resuelta
          </span>
        ) : null}
      </div>
      <span className="absolute top-3 right-3 rounded-md bg-slate-950/75 px-2 py-0.5 text-[11px] font-bold text-white shadow-md backdrop-blur-xs">
        <span aria-hidden="true">⏱️ </span>
        {formatTimeAgo(alert.created_at)}
      </span>
    </div>
  );
}
