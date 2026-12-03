"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";

import { TextAreaField } from "@/components/adoptions/QuestionnaireFields";
import {
  ActionDialog,
  DIALOG_SECONDARY_BUTTON_CLASSES,
  DialogError,
} from "@/components/ui/ActionDialog";
import {
  DEFAULT_HIDDEN_REASON,
  type HideAlertValues,
  hideAlert,
  hideAlertSchema,
  MAX_HIDDEN_REASON_LENGTH,
} from "@/lib/alerts/moderation";
import type { AlertModerationItem } from "@/lib/alerts/types";
import { ApiError } from "@/lib/api/client";
import { getActionErrorMessage } from "@/lib/api/errors";

const REASON_FIELD_ID = "hide-alert-reason";

export interface HideAlertModalProps {
  alert: AlertModerationItem;
  onClose: () => void;
  onHidden: (alert: AlertModerationItem) => void;
  /** Avisa que falló (la lista puede haber cambiado: se vuelve a pedir al cerrar). */
  onFailed: () => void;
}

/** Confirmación para ocultar una alerta, con motivo opcional que lee quien la publicó. */
export function HideAlertModal({
  alert,
  onClose,
  onHidden,
  onFailed,
}: HideAlertModalProps) {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setError: setFieldError,
    formState: { errors },
  } = useForm<HideAlertValues>({
    resolver: zodResolver(hideAlertSchema),
    defaultValues: { reason: "" },
  });

  // El foco arranca en "Cancelar": ocultar tiene que ser una decisión explícita
  useEffect(() => {
    document.getElementById(`${REASON_FIELD_ID}-cancel`)?.focus();
  }, []);

  async function submit(values: HideAlertValues) {
    setError(null);
    setIsSubmitting(true);
    try {
      onHidden(await hideAlert(alert.id, values.reason));
    } catch (caught) {
      const reasonError =
        caught instanceof ApiError ? caught.fieldErrors.reason?.[0] : undefined;
      if (reasonError) {
        setFieldError(
          "reason",
          { type: "server", message: reasonError },
          { shouldFocus: true },
        );
      } else {
        setError(getActionErrorMessage(caught, ["reason"]));
        onFailed();
      }
      setIsSubmitting(false);
    }
  }

  return (
    <ActionDialog
      kickerTone="violet"
      autoFocusClose={false}
      kicker="Alerta de la comunidad"
      title="Ocultar alerta"
      isBusy={isSubmitting}
      onClose={onClose}
    >
      <form
        noValidate
        onSubmit={(event) => {
          if (isSubmitting) {
            event.preventDefault();
            return;
          }
          void handleSubmit(submit)(event);
        }}
        className="flex flex-col gap-4"
      >
        <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-200">
          ¿Ocultar la alerta <strong>{alert.title}</strong>? Sale del listado,
          del mapa y de la ficha pública. Quien la publicó la sigue viendo en
          &quot;Mis alertas&quot;, con el motivo.{" "}
          <strong>No se puede deshacer.</strong>
        </p>
        <DialogError message={error} />
        <TextAreaField
          id={REASON_FIELD_ID}
          label="Motivo (opcional)"
          required={false}
          rows={3}
          help={`Si lo dejás vacío, se guarda: "${DEFAULT_HIDDEN_REASON}" Hasta ${MAX_HIDDEN_REASON_LENGTH} caracteres.`}
          registration={register("reason")}
          error={errors.reason}
        />
        <div className="flex gap-3 pt-1">
          <button
            id={`${REASON_FIELD_ID}-cancel`}
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
            className={DIALOG_SECONDARY_BUTTON_CLASSES}
          >
            Cancelar
          </button>
          <button
            type="submit"
            disabled={isSubmitting}
            className="min-h-[44px] flex-1 rounded-xl bg-red-700 py-3 text-sm font-bold text-white shadow-md transition-all hover:bg-red-800 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-red-500 focus-visible:ring-offset-2 active:scale-95 disabled:pointer-events-none disabled:opacity-60 dark:focus-visible:ring-offset-slate-900"
          >
            {isSubmitting ? "Ocultando…" : "Ocultar"}
          </button>
        </div>
      </form>
    </ActionDialog>
  );
}
