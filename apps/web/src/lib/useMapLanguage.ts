import { useEffect, useState } from "react";
import type { MapLanguage } from "../components/VectorBaseLayer";

const KEY = "coldchain:map-language";

function initial(): MapLanguage {
  try {
    const saved = localStorage.getItem(KEY);
    if (saved === "en" || saved === "ar") return saved;
  } catch {
    // storage blocked: fall through
  }
  return navigator.language.toLowerCase().startsWith("ar") ? "ar" : "en";
}

/** Map label language, remembered in this browser. */
export function useMapLanguage() {
  const [language, setLanguage] = useState<MapLanguage>(initial);

  useEffect(() => {
    try {
      localStorage.setItem(KEY, language);
    } catch {
      // ignore
    }
  }, [language]);

  return [language, setLanguage] as const;
}
