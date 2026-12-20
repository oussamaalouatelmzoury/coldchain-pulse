import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { fetchOpenAlerts, fetchShipments } from "./lib/api";
import { useLive } from "./lib/useLive";
import LiveMap from "./components/LiveMap";
import AlertsPanel from "./components/AlertsPanel";

export default function App() {
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const shipments = useQuery({ queryKey: ["shipments"], queryFn: fetchShipments });
  const alerts = useQuery({ queryKey: ["alerts"], queryFn: fetchOpenAlerts });
  useLive();

  const list = shipments.data ?? [];
  const inAlert = list.filter((s) => s.openAlerts > 0).length;

  return (
    <div className="layout">
      <header>
        <h1>ColdChain Pulse</h1>
        <div className="kpis">
          <span><b>{list.length}</b> shipments</span>
          <span><b>{list.filter((s) => s.last).length}</b> reporting</span>
          <span className={inAlert ? "danger" : ""}><b>{inAlert}</b> with alerts</span>
        </div>
      </header>
      <main>
        <LiveMap shipments={list} selectedId={selectedId} onSelect={setSelectedId} />
        <AlertsPanel alerts={alerts.data ?? []} shipments={list} onSelect={setSelectedId} />
      </main>
    </div>
  );
}
