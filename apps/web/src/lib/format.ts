import type { Alert } from "./types";

export const TYPE_LABEL: Record<string, string> = {
  TEMP_EXCURSION: "Temperature",
  DOOR_OPEN: "Door open",
  OFF_ROUTE: "Off route",
};

/** 45s, 12m, 1h 05m */
export function formatDuration(seconds: number): string {
  if (seconds < 60) return `${seconds}s`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m`;
  return `${Math.floor(minutes / 60)}h ${String(minutes % 60).padStart(2, "0")}m`;
}

/** Seconds the alert lasted, or has lasted so far if it is still open. */
export function alertDuration(a: Pick<Alert, "started_at" | "resolved_at">, now = Date.now()) {
  const end = a.resolved_at ? Date.parse(a.resolved_at) : now;
  return Math.max(0, Math.round((end - Date.parse(a.started_at)) / 1000));
}
