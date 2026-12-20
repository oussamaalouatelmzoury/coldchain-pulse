import type { Alert, Shipment } from "../lib/types";
import { acknowledgeAlert } from "../lib/api";

interface Props {
  alerts: Alert[];
  shipments: Shipment[];
  onSelect: (shipmentId: number) => void;
}

export default function AlertsPanel({ alerts, shipments, onSelect }: Props) {
  const byId = new Map(shipments.map((s) => [s.id, s]));

  return (
    <aside className="panel">
      <h2>Open alerts ({alerts.length})</h2>
      {alerts.length === 0 && <p className="muted">All shipments within range.</p>}
      <ul>
        {alerts.map((a) => {
          const s = byId.get(a.shipment_id);
          return (
            <li key={a.id} className={`alert ${a.severity}`} onClick={() => onSelect(a.shipment_id)}>
              <div className="alert-head">
                <span className="badge">{a.type.replace("_", " ")}</span>
                <time>{new Date(a.started_at).toLocaleTimeString()}</time>
              </div>
              <div>{a.message}</div>
              {s && <div className="muted">{s.deviceSerial} · {s.product} → {s.destination}</div>}
              {!a.acknowledged && (
                <button onClick={(e) => { e.stopPropagation(); acknowledgeAlert(a.id); }}>
                  Acknowledge
                </button>
              )}
            </li>
          );
        })}
      </ul>
    </aside>
  );
}
