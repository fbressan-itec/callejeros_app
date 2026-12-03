"use client";

import { useCallback, useEffect, useState } from "react";

import { fetchAlertById } from "@/lib/alerts/api";
import type { AlertItem } from "@/lib/alerts/types";
import { ApiError } from "@/lib/api/client";
import { ERROR_MESSAGES } from "@/lib/api/errors";

type AlertFetchResult =
  | { status: "not_found" }
  | { status: "error"; message: string }
  | { status: "success"; alert: AlertItem };

export type AlertDetailState = { status: "loading" } | AlertFetchResult;

/** Pide una alerta. Con `alertId` en `null` (dirección inválida), "no encontrada". */
export function useAlertDetail(alertId: number | null) {
  const [reloadCount, setReloadCount] = useState(0);
  const [fetched, setFetched] = useState<{
    key: string;
    result: AlertFetchResult;
  } | null>(null);

  const requestKey = alertId === null ? null : `${alertId}:${reloadCount}`;

  useEffect(() => {
    if (alertId === null || requestKey === null) return;
    const controller = new AbortController();

    fetchAlertById(alertId, { signal: controller.signal })
      .then((alert) => {
        if (controller.signal.aborted) return;
        setFetched({ key: requestKey, result: { status: "success", alert } });
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError && error.status === 404) {
          setFetched({ key: requestKey, result: { status: "not_found" } });
          return;
        }
        const message =
          error instanceof ApiError ? error.message : ERROR_MESSAGES.unknown;
        setFetched({ key: requestKey, result: { status: "error", message } });
      });

    return () => controller.abort();
  }, [alertId, requestKey]);

  const state: AlertDetailState =
    requestKey === null
      ? { status: "not_found" }
      : fetched?.key === requestKey
        ? fetched.result
        : { status: "loading" };

  const retry = useCallback(() => setReloadCount((prev) => prev + 1), []);

  /** Muestra la alerta que devolvió una acción (por ejemplo, ya resuelta) sin volver a pedirla. */
  const replaceAlert = useCallback(
    (alert: AlertItem) => {
      if (requestKey === null) return;
      setFetched({ key: requestKey, result: { status: "success", alert } });
    },
    [requestKey],
  );

  return { state, retry, replaceAlert };
}
