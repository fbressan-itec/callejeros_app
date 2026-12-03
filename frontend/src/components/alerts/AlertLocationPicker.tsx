"use client";

import type L from "leaflet";
import dynamic from "next/dynamic";
import { useCallback, useRef, useState } from "react";

import { LoadingScreen } from "@/components/ui/LoadingScreen";
import { isFarFromRioCuarto, type MapPoint } from "@/lib/alerts/map";

// Leaflet usa `window`: se carga solo en el navegador
const AlertLocationMap = dynamic(
  () => import("@/components/alerts/AlertLocationMap"),
  {
    ssr: false,
    loading: () => (
      <LoadingScreen message="Cargando mapa..." variant="section" />
    ),
  },
);

const LOCATED_ZOOM = 16;

const SECONDARY_BUTTON_CLASSES =
  "inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 text-xs font-bold text-slate-700 transition-all hover:bg-slate-100 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-orange-500 focus-visible:ring-offset-2 active:scale-95 disabled:pointer-events-none disabled:opacity-60 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700 dark:focus-visible:ring-offset-slate-800";

export const GEOLOCATION_DENIED_ERROR =
  "No nos diste permiso para usar tu ubicación. Tocá el mapa para marcar el punto.";
export const GEOLOCATION_FAILED_ERROR =
  "No pudimos obtener tu ubicación. Tocá el mapa para marcar el punto.";

export interface AlertLocationPickerProps {
  value: MapPoint | null;
  onChange: (point: MapPoint) => void;
  error?: string;
}

/**
 * Punto de la alerta debajo del texto de ubicación: se toca el mapa, se usa "mi ubicación"
 * o, con el teclado, se mueve el mapa con las flechas y se marca el centro.
 */
export function AlertLocationPicker({
  value,
  onChange,
  error,
}: AlertLocationPickerProps) {
  const mapRef = useRef<L.Map | null>(null);
  const [isLocating, setIsLocating] = useState(false);
  const [locationError, setLocationError] = useState<string | null>(null);

  const handleReady = useCallback((map: L.Map) => {
    mapRef.current = map;
  }, []);

  const handlePick = useCallback(
    (point: MapPoint) => {
      setLocationError(null);
      onChange(point);
    },
    [onChange],
  );

  function handleUseMyLocation() {
    if (!navigator.geolocation) {
      setLocationError(GEOLOCATION_FAILED_ERROR);
      return;
    }
    setIsLocating(true);
    setLocationError(null);
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        setIsLocating(false);
        const point = {
          latitude: coords.latitude,
          longitude: coords.longitude,
        };
        mapRef.current?.flyTo([point.latitude, point.longitude], LOCATED_ZOOM);
        handlePick(point);
      },
      (positionError) => {
        setIsLocating(false);
        setLocationError(
          positionError.code === positionError.PERMISSION_DENIED
            ? GEOLOCATION_DENIED_ERROR
            : GEOLOCATION_FAILED_ERROR,
        );
      },
      { enableHighAccuracy: true, timeout: 10_000 },
    );
  }

  function handleMarkCenter() {
    const center = mapRef.current?.getCenter();
    if (center) handlePick({ latitude: center.lat, longitude: center.lng });
  }

  const message = locationError ?? error;

  return (
    <div className="mt-3 space-y-2">
      <p
        id="alert-point-help"
        className="text-xs text-slate-600 dark:text-slate-300"
      >
        Tocá el mapa donde está el animal. Guardamos solo la cuadra, no la
        dirección exacta. Con el teclado, mové el mapa con las flechas y marcá
        el centro.
      </p>

      <div
        className={`relative isolate h-56 overflow-hidden rounded-2xl border-2 bg-slate-200 sm:h-64 dark:bg-slate-800 ${
          message ? "border-red-500" : "border-slate-300 dark:border-slate-700"
        }`}
      >
        <AlertLocationMap
          value={value}
          onPick={handlePick}
          onReady={handleReady}
        />
        {/* Mira del centro, para "Marcar el centro del mapa" */}
        <span
          aria-hidden="true"
          className="pointer-events-none absolute top-1/2 left-1/2 z-[500] h-5 w-5 -translate-x-1/2 -translate-y-1/2 before:absolute before:top-1/2 before:left-0 before:h-0.5 before:w-full before:-translate-y-1/2 before:bg-slate-900/70 after:absolute after:top-0 after:left-1/2 after:h-full after:w-0.5 after:-translate-x-1/2 after:bg-slate-900/70 dark:before:bg-white/80 dark:after:bg-white/80"
        />
      </div>

      <div className="flex flex-wrap gap-2">
        <button
          id="alert-point-locate"
          type="button"
          onClick={handleUseMyLocation}
          disabled={isLocating}
          className={SECONDARY_BUTTON_CLASSES}
        >
          {isLocating ? "Buscando tu ubicación..." : "📍 Usar mi ubicación"}
        </button>
        <button
          type="button"
          onClick={handleMarkCenter}
          className={SECONDARY_BUTTON_CLASSES}
        >
          ➕ Marcar el centro del mapa
        </button>
      </div>

      <div aria-live="polite">
        {value && !message ? (
          <p className="text-xs font-bold text-emerald-700 dark:text-emerald-400">
            ✓ Punto marcado en el mapa.
          </p>
        ) : null}
        {value && isFarFromRioCuarto(value) ? (
          <p className="mt-1 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
            ⚠️ El punto quedó lejos de Río Cuarto. Revisalo antes de publicar:
            si está bien, podés seguir igual.
          </p>
        ) : null}
      </div>

      {message ? (
        <p
          id="alert-point-error"
          role="alert"
          className="text-xs font-semibold text-red-600 dark:text-red-400"
        >
          {message}
        </p>
      ) : null}
    </div>
  );
}
