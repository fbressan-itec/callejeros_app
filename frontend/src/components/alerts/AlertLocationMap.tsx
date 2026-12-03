"use client";

import L from "leaflet";
import { Marker, useMapEvents } from "react-leaflet";

import BaseMap from "@/components/maps/BaseMap";
import type { MapPoint } from "@/lib/alerts/map";

const POINT_ICON = L.divIcon({
  className: "",
  html: '<span aria-hidden="true" class="flex h-11 w-11 items-center justify-center rounded-full bg-red-600 text-xl shadow-xl ring-4 ring-white dark:ring-slate-900">📍</span>',
  iconSize: [44, 44],
});

function PickOnClick({ onPick }: { onPick: (point: MapPoint) => void }) {
  useMapEvents({
    click: ({ latlng }) =>
      onPick({ latitude: latlng.lat, longitude: latlng.lng }),
  });
  return null;
}

export interface AlertLocationMapProps {
  value: MapPoint | null;
  onPick: (point: MapPoint) => void;
  onReady: (map: L.Map) => void;
}

/** Mapa del formulario: tocarlo marca el punto. Se importa solo en el navegador. */
export default function AlertLocationMap({
  value,
  onPick,
  onReady,
}: AlertLocationMapProps) {
  return (
    <BaseMap
      ariaLabel="Mapa para marcar dónde está el animal"
      zoom={13}
      onReady={onReady}
    >
      <PickOnClick onPick={onPick} />
      {value ? (
        <Marker
          position={[value.latitude, value.longitude]}
          icon={POINT_ICON}
          interactive={false}
          keyboard={false}
        />
      ) : null}
    </BaseMap>
  );
}
