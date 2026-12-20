import type { Alert, Shipment, TemperatureSeries } from "./types";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`/api${path}`);
  if (!res.ok) throw new Error(`${res.status} ${path}`);
  return res.json() as Promise<T>;
}

export const fetchShipments = () => get<Shipment[]>("/shipments");
export const fetchOpenAlerts = () => get<Alert[]>("/alerts?status=open");
export const fetchTemperature = (shipmentId: number, minutes: number) =>
  get<TemperatureSeries>(`/shipments/${shipmentId}/temperature?minutes=${minutes}`);

export async function acknowledgeAlert(id: number) {
  await fetch(`/api/alerts/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ acknowledged: true }),
  });
}
