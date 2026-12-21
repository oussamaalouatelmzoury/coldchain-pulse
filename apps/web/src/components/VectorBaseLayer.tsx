import { useEffect, useRef } from "react";
import { useMap } from "react-leaflet";
import { maplibreGL } from "@maplibre/maplibre-gl-leaflet";
import {
  setRTLTextPlugin,
  setWorkerUrl,
  type ExpressionSpecification,
  type Map as MaplibreMap,
} from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import "maplibre-gl/dist/maplibre-gl.css";

export type MapLanguage = "en" | "ar";

// Free vector tiles from OpenStreetMap data, no API key
const STYLE = "https://tiles.openfreemap.org/styles/positron";
const ATTRIBUTION =
  '<a href="https://openfreemap.org" target="_blank">OpenFreeMap</a> © <a href="https://www.openmaptiles.org/" target="_blank">OpenMapTiles</a> Data from <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a>';

// Source layers whose labels are place, road and water names
const NAMED_LAYERS = new Set([
  "place",
  "water_name",
  "waterway",
  "transportation_name",
  "poi",
  "aerodrome_label",
  "mountain_peak",
  "park",
]);

setWorkerUrl(workerUrl);
// Arabic needs this plugin for right-to-left order and joined letters. Loaded only when needed.
try {
  void Promise.resolve(
    setRTLTextPlugin("https://unpkg.com/@mapbox/mapbox-gl-rtl-text@0.2.3/mapbox-gl-rtl-text.min.js", true),
  ).catch(() => {});
} catch {
  // Already registered (hot reload in development)
}

function labelField(language: MapLanguage): ExpressionSpecification {
  // Fall back to the local name when a place has no name in the chosen language
  return language === "ar"
    ? ["coalesce", ["get", "name:ar"], ["get", "name"]]
    : ["coalesce", ["get", "name:en"], ["get", "name:latin"], ["get", "name"]];
}

function applyLanguage(map: MaplibreMap, language: MapLanguage) {
  for (const layer of map.getStyle().layers) {
    if (layer.type !== "symbol" || !layer.layout?.["text-field"]) continue;
    if (!("source-layer" in layer) || !NAMED_LAYERS.has(layer["source-layer"] ?? "")) continue;
    if (layer.id.includes("shield")) continue; // road numbers, not names
    map.setLayoutProperty(layer.id, "text-field", labelField(language));
  }
}

/** Vector basemap inside Leaflet, with labels in the chosen language. */
export default function VectorBaseLayer({ language }: { language: MapLanguage }) {
  const map = useMap();
  const glRef = useRef<ReturnType<typeof maplibreGL> | null>(null);

  useEffect(() => {
    const gl = maplibreGL({ style: STYLE, attribution: ATTRIBUTION } as never).addTo(map);
    glRef.current = gl;
    return () => {
      gl.remove();
      glRef.current = null;
    };
  }, [map]);

  useEffect(() => {
    const vector = glRef.current?.getMaplibreMap();
    if (!vector) return;
    const apply = () => applyLanguage(vector, language);
    if (vector.isStyleLoaded()) apply();
    else vector.once("load", apply);
  }, [language]);

  return null;
}
