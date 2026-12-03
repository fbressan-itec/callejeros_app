"use client";

import "leaflet/dist/leaflet.css";

import type L from "leaflet";
import { type ReactNode, useEffect, useState } from "react";
import { MapContainer, TileLayer, useMap, ZoomControl } from "react-leaflet";

import {
  OSM_ATTRIBUTION,
  OSM_TILE_URL,
  RIO_CUARTO_CENTER,
} from "@/lib/alerts/map";

/** En pantallas táctiles, un dedo mueve la página y dos mueven el mapa. */
function isTouchScreen(): boolean {
  return window.matchMedia?.("(pointer: coarse)").matches ?? false;
}

interface MapSetupProps {
  ariaLabel: string;
  onReady?: (map: L.Map) => void;
}

/** Nombre del mapa para lectores de pantalla y atribución sin el prefijo de Leaflet. */
function MapSetup({ ariaLabel, onReady }: MapSetupProps) {
  const map = useMap();

  useEffect(() => {
    const container = map.getContainer();
    container.setAttribute("role", "region");
    container.setAttribute("aria-label", ariaLabel);
    map.attributionControl.setPrefix(false);
    onReady?.(map);
  }, [map, ariaLabel, onReady]);

  return null;
}

export interface BaseMapProps {
  ariaLabel: string;
  zoom?: number;
  /** Recibe el mapa de Leaflet cuando está listo (para moverlo o leer su centro). */
  onReady?: (map: L.Map) => void;
  children?: ReactNode;
}

/**
 * Mapa de OpenStreetMap centrado en Río Cuarto, con botones + y − de 44px y modo oscuro.
 * Usa `window`: se importa solo en el navegador (`dynamic` con `ssr: false`).
 */
export default function BaseMap({
  ariaLabel,
  zoom = 12,
  onReady,
  children,
}: BaseMapProps) {
  const [mapKey, setMapKey] = useState(0);

  // Next guarda la pantalla oculta al navegar (cacheComponents) y corre las limpiezas: Leaflet
  // destruye su mapa. Con otra key, al volver se arma uno nuevo en lugar de quedar roto.
  useEffect(() => () => setMapKey((key) => key + 1), []);

  return (
    <MapContainer
      key={mapKey}
      center={RIO_CUARTO_CENTER}
      zoom={zoom}
      dragging={!isTouchScreen()}
      scrollWheelZoom={false}
      zoomControl={false}
      className="h-full w-full bg-slate-200 font-sans focus-visible:outline-4 focus-visible:-outline-offset-4 focus-visible:outline-orange-500 dark:bg-slate-800 [&_.leaflet-bar_a]:h-11! [&_.leaflet-bar_a]:w-11! [&_.leaflet-bar_a]:leading-[44px]! [&_.leaflet-bar_a]:text-slate-800! [&_.leaflet-control-attribution]:pr-5! dark:[&_.leaflet-tile-pane]:brightness-90 dark:[&_.leaflet-tile-pane]:contrast-90 dark:[&_.leaflet-tile-pane]:hue-rotate-180 dark:[&_.leaflet-tile-pane]:invert"
    >
      <MapSetup ariaLabel={ariaLabel} onReady={onReady} />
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
      {children}
    </MapContainer>
  );
}
