import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { fetchOpenAlerts, fetchShipments } from "./lib/api";
import { useLive } from "./lib/useLive";
import { useMapLanguage } from "./lib/useMapLanguage";
import LiveMap from "./components/LiveMap";
import AlertsPanel from "./components/AlertsPanel";
import ShipmentDetail from "./components/ShipmentDetail";

export default function App() {
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [language, setLanguage] = useMapLanguage();
  const shipments = useQuery({ queryKey: ["shipments"], queryFn: fetchShipments });
  const alerts = useQuery({ queryKey: ["alerts"], queryFn: fetchOpenAlerts });
  useLive();

  const list = shipments.data ?? [];
  const inAlert = list.filter((s) => s.openAlerts > 0).length;
  const selected = list.find((s) => s.id === selectedId);

  return (
    <div className="layout">
      <header>
        <h1>ColdChain Pulse</h1>
        <div className="kpis">
          <span><b>{list.length}</b> shipments</span>
          <span><b>{list.filter((s) => s.last).length}</b> reporting</span>
          <span className={inAlert ? "danger" : ""}><b>{inAlert}</b> with alerts</span>
        </div>
        <div className="lang" role="group" aria-label="Map language">
          <button aria-pressed={language === "en"} className={language === "en" ? "active" : ""} onClick={() => setLanguage("en")}>
            EN
          </button>
          <button lang="ar" aria-pressed={language === "ar"} className={language === "ar" ? "active" : ""} onClick={() => setLanguage("ar")}>
            عربي
          </button>
        </div>
      </header>
      <main>
        <LiveMap shipments={list} selectedId={selectedId} onSelect={setSelectedId} language={language} />
        <aside className="panel">
          {selected && <ShipmentDetail shipment={selected} onClose={() => setSelectedId(null)} />}
          <AlertsPanel alerts={alerts.data ?? []} shipments={list} onSelect={setSelectedId} />
        </aside>
      </main>
    </div>
  );
}