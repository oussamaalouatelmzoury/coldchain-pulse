import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fetchTemperature } from "../lib/api";
import type { Shipment } from "../lib/types";

const RANGES = [
  { label: "15m", minutes: 15 },
  { label: "1h", minutes: 60 },
  { label: "6h", minutes: 360 },
  { label: "24h", minutes: 1440 },
];

const clock = (iso: string) =>
  new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

const degrees = (value: unknown) =>
  Array.isArray(value)
    ? `${Number(value[0]).toFixed(1)} – ${Number(value[1]).toFixed(1)} °C`
    : `${Number(value).toFixed(1)} °C`;

export default function TemperatureChart({ shipment }: { shipment: Shipment }) {
  const [minutes, setMinutes] = useState(60);
  const series = useQuery({
    queryKey: ["temperature", shipment.id, minutes],
    queryFn: () => fetchTemperature(shipment.id, minutes),
    refetchInterval: 15_000,
  });

  const points = (series.data?.points ?? []).map((p) => ({
    ...p,
    range: [p.min, p.max] as [number, number],
  }));
  const low = Math.min(shipment.tempMin - 2, ...points.map((p) => p.min));
  const high = Math.max(shipment.tempMax + 2, ...points.map((p) => p.max));

  return (
    <div className="chart">
      <div className="chart-head">
        <h3>Temperature</h3>
        <div className="ranges" role="group" aria-label="Time range">
          {RANGES.map((r) => (
            <button
              key={r.minutes}
              className={r.minutes === minutes ? "active" : ""}
              aria-pressed={r.minutes === minutes}
              onClick={() => setMinutes(r.minutes)}
            >
              {r.label}
            </button>
          ))}
        </div>
      </div>

      {series.isLoading ? (
        <p className="muted">Loading…</p>
      ) : points.length === 0 ? (
        <p className="muted">No readings in this period yet.</p>
      ) : (
        <ResponsiveContainer width="100%" height={200}>
          <ComposedChart data={points} margin={{ top: 8, right: 8, bottom: 0, left: -18 }}>
            <CartesianGrid stroke="#1e293b" vertical={false} />
            <ReferenceArea
              y1={shipment.tempMin}
              y2={shipment.tempMax}
              fill="#16a34a"
              fillOpacity={0.12}
              ifOverflow="extendDomain"
            />
            <XAxis
              dataKey="time"
              tickFormatter={clock}
              stroke="#64748b"
              fontSize={11}
              minTickGap={32}
            />
            <YAxis
              domain={[Math.floor(low), Math.ceil(high)]}
              stroke="#64748b"
              fontSize={11}
              unit="°"
              allowDecimals={false}
            />
            <Tooltip
              contentStyle={{ background: "#0f172a", border: "1px solid #334155", fontSize: 12 }}
              labelFormatter={(label) => clock(String(label))}
              formatter={degrees}
            />
            <Area
              dataKey="range"
              name="Min – max"
              stroke="none"
              fill="#3b82f6"
              fillOpacity={0.2}
              isAnimationActive={false}
            />
            <Line
              dataKey="avg"
              name="Average"
              stroke="#60a5fa"
              strokeWidth={2}
              dot={false}
              isAnimationActive={false}
            />
          </ComposedChart>
        </ResponsiveContainer>
      )}

      <p className="muted">
        Green band: safe range {shipment.tempMin}–{shipment.tempMax} °C
        {series.data && ` · ${series.data.bucketSeconds}s buckets`}
      </p>
    </div>
  );
}