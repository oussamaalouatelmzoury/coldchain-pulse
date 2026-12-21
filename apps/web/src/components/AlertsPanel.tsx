import { useState } from "react";
import type { Alert, Shipment } from "../lib/types";
import AlertHistory from "./AlertHistory";
import AlertList from "./AlertList";

interface Props {
  alerts: Alert[];
  shipments: Shipment[];
  onSelect: (shipmentId: number) => void;
}

export default function AlertsPanel({ alerts, shipments, onSelect }: Props) {
  const [tab, setTab] = useState<"open" | "history">("open");

  return (
    <section>
      <div className="tabs" role="tablist" aria-label="Alerts">
        <button
          role="tab"
          aria-selected={tab === "open"}
          className={tab === "open" ? "active" : ""}
          onClick={() => setTab("open")}
        >
          Open ({alerts.length})
        </button>
        <button
          role="tab"
          aria-selected={tab === "history"}
          className={tab === "history" ? "active" : ""}
          onClick={() => setTab("history")}
        >
          History
        </button>
      </div>

      {tab === "open" ? (
        <AlertList
          alerts={alerts}
          shipments={shipments}
          onSelect={onSelect}
          empty="All shipments within range."
        />
      ) : (
        <AlertHistory shipments={shipments} onSelect={onSelect} />
      )}
    </section>
  );
}
