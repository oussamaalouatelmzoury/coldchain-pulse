import { useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import type { Alert, LiveEvent, Shipment } from "./types";
import { getToken } from "./session";

/** Subscribes to /ws/live and patches the React Query cache in place. */
export function useLive() {
  const qc = useQueryClient();

  useEffect(() => {
    let ws: WebSocket;
    let retry: ReturnType<typeof setTimeout>;

    // History and stats are refetched instead of patched: they depend on filters
    const refreshHistory = () => qc.invalidateQueries({ queryKey: ["alert-history"] });

    const connect = () => {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      ws = new WebSocket(
        `${proto}://${location.host}/api/ws/live?token=${encodeURIComponent(getToken() ?? "")}`,
      );
      ws.onclose = () => (retry = setTimeout(connect, 2000));
      ws.onmessage = (msg) => {
        const e = JSON.parse(msg.data) as LiveEvent;

        if (e.type === "reading") {
          qc.setQueryData<Shipment[]>(["shipments"], (list) =>
            list?.map((s) =>
              s.id === e.shipmentId
                ? { ...s, last: { time: e.time, lat: e.lat, lng: e.lng, temp: e.temp, doorOpen: e.doorOpen } }
                : s,
            ),
          );
        } else if (e.type === "alert_opened") {
          const alert: Alert = {
            id: e.id,
            shipment_id: e.shipmentId,
            type: e.alertType,
            severity: e.severity,
            message: e.message,
            started_at: e.startedAt,
            resolved_at: null,
            acknowledged: false,
          };
          qc.setQueryData<Alert[]>(["alerts"], (list) => [alert, ...(list ?? [])]);
          qc.setQueryData<Shipment[]>(["shipments"], (list) =>
            list?.map((s) => (s.id === e.shipmentId ? { ...s, openAlerts: s.openAlerts + 1 } : s)),
          );
          refreshHistory();
        } else if (e.type === "alert_resolved") {
          qc.setQueryData<Alert[]>(["alerts"], (list) => list?.filter((a) => a.id !== e.id));
          qc.setQueryData<Shipment[]>(["shipments"], (list) =>
            list?.map((s) =>
              s.id === e.shipmentId ? { ...s, openAlerts: Math.max(0, s.openAlerts - 1) } : s,
            ),
          );
          refreshHistory();
        } else if (e.type === "alert_acknowledged") {
          qc.setQueryData<Alert[]>(["alerts"], (list) =>
            list?.map((a) => (a.id === e.id ? { ...a, acknowledged: e.acknowledged } : a)),
          );
          refreshHistory();
        }
      };
    };

    connect();
    return () => {
      clearTimeout(retry);
      ws.onclose = null;
      ws.close();
    };
  }, [qc]);
}
