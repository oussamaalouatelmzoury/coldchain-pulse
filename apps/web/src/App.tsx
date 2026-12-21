import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchOpenAlerts, fetchShipments } from "./lib/api";
import { useLive } from "./lib/useLive";
import { useMapLanguage } from "./lib/useMapLanguage";
import { useSession } from "./lib/session";
import AlertsPanel from "./components/AlertsPanel";
import KpiBar from "./components/KpiBar";
import LiveMap from "./components/LiveMap";
import LoginView from "./components/LoginView";
import ShipmentDetail from "./components/ShipmentDetail";

export default function App() {
  const { session } = useSession();
  return session ? <Dashboard /> : <LoginView />;
}

function Dashboard() {
  const { session, signOut } = useSession();
  const qc = useQueryClient();
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [language, setLanguage] = useMapLanguage();
  const shipments = useQuery({ queryKey: ["shipments"], queryFn: fetchShipments });
  const alerts = useQuery({ queryKey: ["alerts"], queryFn: fetchOpenAlerts });
  useLive();

  const list = shipments.data ?? [];
  const selected = list.find((s) => s.id === selectedId);

  function logOut() {
    qc.clear(); // no data from this session stays in memory
    signOut();
  }

  return (
    <div className="layout">
      <header>
        <h1>ColdChain Pulse</h1>
        <KpiBar shipments={list} />
        <div className="header-right">
          <div className="lang" role="group" aria-label="Map language">
            <button aria-pressed={language === "en"} className={language === "en" ? "active" : ""} onClick={() => setLanguage("en")}>
              EN
            </button>
            <button lang="ar" aria-pressed={language === "ar"} className={language === "ar" ? "active" : ""} onClick={() => setLanguage("ar")}>
              عربي
            </button>
          </div>
          <div className="user">
            <span className={`role ${session?.role}`}>{session?.role}</span>
            <button className="logout" onClick={logOut}>Log out</button>
          </div>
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
