import { useState } from "react";
import type { Alert, Shipment } from "../lib/types";
import { useSession } from "../lib/session";
import AlertHistory from "./AlertHistory";
import AlertList from "./AlertList";
import AssistantChat from "./AssistantChat";

interface Props {
  alerts: Alert[];
  shipments: Shipment[];
  onSelect: (shipmentId: number) => void;
}

type Tab = "open" | "history" | "assistant";

export default function AlertsPanel({ alerts, shipments, onSelect }: Props) {
  const [tab, setTab] = useState<Tab>("open");
  const canAct = useSession().session?.role === "operator";

  const tabButton = (id: Tab, label: string) => (
    <button
      role="tab"
      aria-selected={tab === id}
      className={tab === id ? "active" : ""}
      onClick={() => setTab(id)}
    >
      {label}
    </button>
  );

  return (
    <section>
      <div className="tabs" role="tablist" aria-label="Alerts and assistant">
        {tabButton("open", `Open (${alerts.length})`)}
        {tabButton("history", "History")}
        {canAct && tabButton("assistant", "Assistant")}
      </div>

      {tab === "open" && (
        <AlertList
          alerts={alerts}
          shipments={shipments}
          onSelect={onSelect}
          empty="All shipments within range."
        />
      )}
      {tab === "history" && <AlertHistory shipments={shipments} onSelect={onSelect} />}
      {canAct && tab === "assistant" && <AssistantChat />}
    </section>
  );
}
