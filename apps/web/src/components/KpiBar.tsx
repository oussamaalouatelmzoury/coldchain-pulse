import { useQuery } from "@tanstack/react-query";
import { fetchKpis } from "../lib/api";
import { formatDuration } from "../lib/format";
import type { Shipment } from "../lib/types";

type Tone = "good" | "warn" | "bad" | undefined;

function Kpi({ label, value, tone }: { label: string; value: string | number; tone?: Tone }) {
  return (
    <div className={`kpi${tone ? ` ${tone}` : ""}`}>
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

const rangeTone = (pct: number | null | undefined): Tone =>
  pct == null ? undefined : pct >= 95 ? "good" : pct >= 85 ? "warn" : "bad";

export default function KpiBar({ shipments }: { shipments: Shipment[] }) {
  // Fleet-wide numbers come from SQL; the live counters come from the WebSocket cache
  const kpis = useQuery({
    queryKey: ["kpis", 24],
    queryFn: () => fetchKpis(24),
    refetchInterval: 15_000,
  });

  const reporting = shipments.filter((s) => s.last).length;
  const withAlerts = shipments.filter((s) => s.openAlerts > 0).length;
  const pct = kpis.data?.timeInRangePct;
  const mttr = kpis.data?.meanResolutionSeconds;

  return (
    <dl className="kpis">
      <Kpi label="Shipments" value={shipments.length} />
      <Kpi label="Reporting" value={reporting} />
      <Kpi label="With alerts" value={withAlerts} tone={withAlerts ? "bad" : undefined} />
      <Kpi label="In range (24 h)" value={pct == null ? "–" : `${pct}%`} tone={rangeTone(pct)} />
      <Kpi label="Mean time to resolve" value={mttr == null ? "–" : formatDuration(mttr)} />
    </dl>
  );
}
