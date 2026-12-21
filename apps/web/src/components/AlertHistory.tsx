import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { fetchAlertHistory, fetchAlertStats } from "../lib/api";
import { formatDuration } from "../lib/format";
import type { AlertType, Shipment } from "../lib/types";
import AlertList from "./AlertList";

const TYPES: [AlertType | "", string][] = [
  ["", "All types"],
  ["TEMP_EXCURSION", "Temperature"],
  ["DOOR_OPEN", "Door open"],
  ["OFF_ROUTE", "Off route"],
];

const PERIODS: [number, string][] = [
  [24, "Last 24 h"],
  [168, "Last 7 days"],
];

interface Props {
  shipments: Shipment[];
  onSelect: (shipmentId: number) => void;
}

export default function AlertHistory({ shipments, onSelect }: Props) {
  const [type, setType] = useState<AlertType | "">("");
  const [hours, setHours] = useState(24);

  const history = useQuery({
    queryKey: ["alert-history", "list", type, hours],
    queryFn: () => fetchAlertHistory({ type, hours }),
    refetchInterval: 30_000,
  });
  const stats = useQuery({
    queryKey: ["alert-history", "stats", hours],
    queryFn: () => fetchAlertStats(hours),
    refetchInterval: 30_000,
  });

  return (
    <div>
      <div className="filters">
        <select
          aria-label="Alert type"
          value={type}
          onChange={(e) => setType(e.target.value as AlertType | "")}
        >
          {TYPES.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
        <select aria-label="Period" value={hours} onChange={(e) => setHours(Number(e.target.value))}>
          {PERIODS.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>

      {stats.data && (
        <p className="muted summary">
          {stats.data.total} alerts · {stats.data.open} open · mean time to resolve{" "}
          {stats.data.meanResolutionSeconds === null
            ? "–"
            : formatDuration(stats.data.meanResolutionSeconds)}
        </p>
      )}

      {history.isLoading || !history.data ? (
        <p className="muted">Loading…</p>
      ) : (
        <>
          <AlertList
            alerts={history.data.items}
            shipments={shipments}
            onSelect={onSelect}
            empty="No alerts in this period."
          />
          {history.data.total > history.data.items.length && (
            <p className="muted">
              Showing the latest {history.data.items.length} of {history.data.total}.
            </p>
          )}
        </>
      )}
    </div>
  );
}
