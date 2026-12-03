"use client";

import "leaflet/dist/leaflet.css";

import L from "leaflet";
import { useEffect, useMemo, useState } from "react";
import {
  MapContainer,
  Marker,
  TileLayer,
  useMap,
  ZoomControl,
} from "react-leaflet";

import {
  ALERT_MARKER_STYLES,
  OSM_ATTRIBUTION,
  OSM_TILE_URL,
  RIO_CUARTO_CENTER,
} from "@/lib/alerts/map";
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

/** En pantallas táctiles, un dedo mueve la página y dos mueven el mapa. */
function isTouchScreen(): boolean {
  return window.matchMedia?.("(pointer: coarse)").matches ?? false;
}

/** Nombre del mapa para lectores de pantalla y atribución sin el prefijo de Leaflet. */
function MapSetup() {
  const map = useMap();

  useEffect(() => {
    const container = map.getContainer();
    container.setAttribute("role", "region");
    container.setAttribute("aria-label", "Mapa de alertas de Río Cuarto");
    map.attributionControl.setPrefix(false);
  }, [map]);

  return null;
}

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
  const [mapKey, setMapKey] = useState(0);

  // Next guarda la pantalla oculta al navegar (cacheComponents) y corre las limpiezas: Leaflet
  // destruye su mapa. Con otra key, al volver se arma uno nuevo en lugar de quedar roto.
  useEffect(() => () => setMapKey((key) => key + 1), []);

  return (
    <MapContainer
      key={mapKey}
      center={RIO_CUARTO_CENTER}
      zoom={12}
      dragging={!isTouchScreen()}
      scrollWheelZoom={false}
      zoomControl={false}
      className="h-full w-full bg-slate-200 font-sans focus-visible:outline-4 focus-visible:-outline-offset-4 focus-visible:outline-orange-500 dark:bg-slate-800 [&_.leaflet-bar_a]:h-11! [&_.leaflet-bar_a]:w-11! [&_.leaflet-bar_a]:leading-[44px]! [&_.leaflet-bar_a]:text-slate-800! [&_.leaflet-control-attribution]:pr-5! dark:[&_.leaflet-tile-pane]:brightness-90 dark:[&_.leaflet-tile-pane]:contrast-90 dark:[&_.leaflet-tile-pane]:hue-rotate-180 dark:[&_.leaflet-tile-pane]:invert"
    >
      <MapSetup />
      <TileLayer
        url={OSM_TILE_URL}
        attribution={OSM_ATTRIBUTION}
        maxZoom={19}
      />
      <ZoomControl
        position="topleft"
        zoomInTitle="Acercar el mapa"
        zoomOutTitle="Alejar el mapa"
      />
      {markers.map((marker) => (
        <AlertMarker key={marker.id} marker={marker} onOpen={onOpen} />
      ))}
    </MapContainer>
  );
}
