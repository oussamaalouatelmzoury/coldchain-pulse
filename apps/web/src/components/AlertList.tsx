import { useQueryClient } from "@tanstack/react-query";
import { acknowledgeAlert } from "../lib/api";
import { alertDuration, formatDuration, TYPE_LABEL } from "../lib/format";
import type { Alert, Shipment } from "../lib/types";
import { useSession } from "../lib/session";

interface Props {
  alerts: Alert[];
  shipments: Shipment[];
  onSelect: (shipmentId: number) => void;
  empty: string;
}

const when = (iso: string) =>
  new Date(iso).toLocaleString([], { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });

export default function AlertList({ alerts, shipments, onSelect, empty }: Props) {
  const qc = useQueryClient();
  const canAct = useSession().session?.role === "operator";
  const byId = new Map(shipments.map((s) => [s.id, s]));

  async function acknowledge(alert: Alert) {
    await acknowledgeAlert(alert.id);
    // Update this tab immediately; the WebSocket event updates every other one
    qc.setQueryData<Alert[]>(["alerts"], (list) =>
      list?.map((a) => (a.id === alert.id ? { ...a, acknowledged: true } : a)),
    );
    qc.invalidateQueries({ queryKey: ["alert-history"] });
  }

  if (alerts.length === 0) return <p className="muted">{empty}</p>;

  return (
    <ul>
      {alerts.map((a) => {
        const s = byId.get(a.shipment_id);
        const duration = formatDuration(alertDuration(a));
        return (
          <li
            key={a.id}
            className={`alert ${a.severity}${a.resolved_at ? " resolved" : ""}`}
            onClick={() => onSelect(a.shipment_id)}
          >
            <div className="alert-head">
              <span className="badge">{TYPE_LABEL[a.type] ?? a.type}</span>
              <time dateTime={a.started_at}>{when(a.started_at)}</time>
            </div>
            <div>{a.message}</div>
            <div className="muted">
              {s && `${s.deviceSerial} · ${s.product} → ${s.destination} · `}
              {a.resolved_at ? `Lasted ${duration}` : `Ongoing for ${duration}`}
              {a.acknowledged && " · Acknowledged"}
            </div>
            {canAct && !a.acknowledged && !a.resolved_at && (
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  void acknowledge(a);
                }}
              >
                Acknowledge
              </button>
            )}
          </li>
        );
      })}
    </ul>
  );
}
