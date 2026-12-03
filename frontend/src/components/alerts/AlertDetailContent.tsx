import Link from "next/link";

import { AlertPhoto } from "@/components/alerts/AlertPhoto";
import { AlertResolveSection } from "@/components/alerts/AlertResolveSection";
import { CopyPhoneButton } from "@/components/alerts/CopyPhoneButton";
import type { AlertDetailState } from "@/components/alerts/useAlertDetail";
import { LoadingScreen } from "@/components/ui/LoadingScreen";
import { RoleBadge } from "@/components/users/RoleBadge";
import { getAlertPublisherName, getPhoneHref } from "@/lib/alerts/format";
import type { AlertItem } from "@/lib/alerts/types";

const PRIMARY_BUTTON_CLASSES =
  "inline-flex min-h-[44px] items-center justify-center rounded-xl bg-orange-700 px-5 text-sm font-bold text-white transition-all hover:bg-orange-800 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 active:scale-95 dark:focus-visible:ring-offset-slate-900";

function AlertData({
  alert,
  onResolved,
}: {
  alert: AlertItem;
  onResolved: (alert: AlertItem) => void;
}) {
  const { contact_phone: phone, published_by: publisher } = alert;

  return (
    <>
      <AlertPhoto
        alert={alert}
        className="h-56 sm:h-64"
        sizes="(min-width: 640px) 512px, 100vw"
      />

      <div className="flex flex-col gap-5 p-5 pb-10">
        <div className="space-y-2">
          <h2 className="font-display text-lg font-bold break-words text-slate-900 dark:text-white">
            {alert.title}
          </h2>
          <div className="flex items-start gap-1.5 text-sm font-semibold text-red-600 dark:text-red-400">
            <span aria-hidden="true">📍</span>
            <span className="min-w-0 break-words">{alert.location_text}</span>
          </div>
          <p className="text-sm leading-relaxed break-words whitespace-pre-line text-slate-700 dark:text-slate-300">
            {alert.description}
          </p>
        </div>

        <div className="space-y-3 rounded-2xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-700 dark:bg-slate-800">
          <div className="flex flex-wrap items-center gap-2 text-xs text-slate-600 dark:text-slate-400">
            <span>
              Publicada por{" "}
              <strong className="text-slate-900 dark:text-white">
                {getAlertPublisherName(publisher)}
              </strong>
            </span>
            <RoleBadge role={publisher.role.code} />
          </div>

          {phone ? (
            <>
              <div className="text-xs text-slate-600 dark:text-slate-400">
                Contacto de quien publicó:{" "}
                <strong className="text-slate-900 dark:text-white">
                  {phone}
                </strong>
              </div>
              <div className="flex gap-2">
                <a
                  href={getPhoneHref(phone)}
                  className="flex min-h-[44px] flex-1 items-center justify-center gap-1.5 rounded-xl bg-emerald-700 px-3 py-2.5 text-sm font-bold text-white shadow-xs transition-all hover:bg-emerald-800 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 active:scale-95 dark:focus-visible:ring-offset-slate-800"
                >
                  📞 Llamar
                </a>
                <CopyPhoneButton
                  phone={phone}
                  className="min-h-[44px] rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-bold text-slate-700 transition-all hover:bg-slate-100 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 active:scale-95 dark:border-slate-600 dark:bg-slate-700 dark:text-slate-200 dark:hover:bg-slate-600 dark:focus-visible:ring-offset-slate-800"
                />
              </div>
            </>
          ) : (
            <p className="text-xs text-slate-600 dark:text-slate-400">
              Quien publicó prefirió no mostrar su teléfono.
            </p>
          )}
        </div>

        <AlertResolveSection alert={alert} onResolved={onResolved} />
      </div>
    </>
  );
}

export interface AlertDetailContentProps {
  state: AlertDetailState;
  onRetry: () => void;
  /** La marcó como resuelta quien la publicó. */
  onResolved: (alert: AlertItem) => void;
}

/** Contenido de la ficha con sus estados; lo usan la ventana y la página propia. */
export function AlertDetailContent({
  state,
  onRetry,
  onResolved,
}: AlertDetailContentProps) {
  if (state.status === "loading") {
    return <LoadingScreen message="Cargando alerta..." variant="section" />;
  }

  if (state.status === "not_found") {
    return (
      <div className="flex flex-col items-center gap-3 px-5 py-16 text-center">
        <span className="block text-4xl" aria-hidden="true">
          🐾
        </span>
        <h2 className="font-display text-xl font-bold text-slate-900 dark:text-white">
          No encontramos esta alerta
        </h2>
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Puede que ya no esté publicada.
        </p>
        <Link href="/alertas" className={PRIMARY_BUTTON_CLASSES}>
          Ver las alertas
        </Link>
      </div>
    );
  }

  if (state.status === "error") {
    return (
      <div
        role="alert"
        className="flex flex-col items-center gap-3 px-5 py-16 text-center"
      >
        <h2 className="font-display text-lg font-bold text-slate-900 dark:text-white">
          No pudimos cargar esta alerta
        </h2>
        <p className="text-sm text-slate-600 dark:text-slate-300">
          {state.message}
        </p>
        <button
          type="button"
          onClick={onRetry}
          className={PRIMARY_BUTTON_CLASSES}
        >
          Reintentar
        </button>
      </div>
    );
  }

  return <AlertData alert={state.alert} onResolved={onResolved} />;
}
