"use client";

import L from "leaflet";
import { useMemo } from "react";
import { Marker } from "react-leaflet";

import BaseMap from "@/components/maps/BaseMap";
import { ALERT_MARKER_STYLES } from "@/lib/alerts/map";
import type { AlertMapMarker, AlertSituation } from "@/lib/alerts/types";

const MARKER_SIZE = 44;

function buildIcon(situation: AlertSituation): L.DivIcon {
  const { icon, className } = ALERT_MARKER_STYLES[situation];
  return L.divIcon({
    className: "group focus:outline-hidden",
    html: `<span aria-hidden="true" class="flex h-11 w-11 items-center justify-center rounded-full text-base shadow-xl transition-transform group-hover:scale-125 group-focus-visible:outline-3 group-focus-visible:outline-offset-2 group-focus-visible:outline-slate-900 dark:group-focus-visible:outline-white motion-reduce:transition-none ${className}">${icon}</span>`,
    iconSize: [MARKER_SIZE, MARKER_SIZE],
  });
}

const MARKER_ICONS: Record<AlertSituation, L.DivIcon> = {
  lost: buildIcon("lost"),
  sighted: buildIcon("sighted"),
  emergency: buildIcon("emergency"),
};

interface AlertMarkerProps {
  marker: AlertMapMarker;
  onOpen: (alertId: number) => void;
}

function AlertMarker({ marker, onOpen }: AlertMarkerProps) {
  const { id, title, situation, latitude, longitude } = marker;
  const name = `${ALERT_MARKER_STYLES[situation].label}: ${title}`;

  const eventHandlers = useMemo<L.LeafletEventHandlerFnMap>(
    () => ({
      add: (event) => {
        (event.target as L.Marker)
          .getElement()
          ?.setAttribute("aria-label", `Ver alerta. ${name}`);
      },
      click: () => onOpen(id),
      keydown: ({ originalEvent }) => {
        if (originalEvent.key !== "Enter" && originalEvent.key !== " ") return;
        originalEvent.preventDefault();
        onOpen(id);
      },
    }),
    [id, name, onOpen],
  );

  return (
    <Marker
      position={[latitude, longitude]}
      icon={MARKER_ICONS[situation]}
      title={name}
      riseOnHover
      eventHandlers={eventHandlers}
    />
  );
}

export interface AlertsMapProps {
  markers: AlertMapMarker[];
  onOpen: (alertId: number) => void;
}

/** Mapa de Leaflet; se importa solo en el navegador (`AlertsMapSection`). */
export default function AlertsMap({ markers, onOpen }: AlertsMapProps) {
  return (
    <BaseMap ariaLabel="Mapa de alertas de Río Cuarto">
      {markers.map((marker) => (
        <AlertMarker key={marker.id} marker={marker} onOpen={onOpen} />
      ))}
    </BaseMap>
  );
}
