import type {
  Alert,
  AlertStats,
  AlertType,
  AssistantAnswer,
  ChatTurn,
  Kpis,
  Page,
  Shipment,
  TemperatureSeries,
} from "./types";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`/api${path}`);
  if (!res.ok) throw new Error(`${res.status} ${path}`);
  return res.json() as Promise<T>;
}

async function getPage<T>(path: string): Promise<Page<T>> {
  const res = await fetch(`/api${path}`);
  if (!res.ok) throw new Error(`${res.status} ${path}`);
  return { items: (await res.json()) as T[], total: Number(res.headers.get("X-Total-Count") ?? 0) };
}

export const fetchShipments = () => get<Shipment[]>("/shipments");
export const fetchOpenAlerts = () => get<Alert[]>("/alerts?status=open");
export const fetchTemperature = (shipmentId: number, minutes: number) =>
  get<TemperatureSeries>(`/shipments/${shipmentId}/temperature?minutes=${minutes}`);

export function fetchAlertHistory({ type, hours }: { type: AlertType | ""; hours: number }) {
  const query = new URLSearchParams({ status: "all", hours: String(hours), limit: "100" });
  if (type) query.set("type", type);
  return getPage<Alert>(`/alerts?${query}`);
}

export const fetchAlertStats = (hours: number) => get<AlertStats>(`/alerts/stats?hours=${hours}`);
export const fetchKpis = (hours: number) => get<Kpis>(`/kpis?hours=${hours}`);

export async function acknowledgeAlert(id: number) {
  const res = await fetch(`/api/alerts/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ acknowledged: true }),
  });
  if (!res.ok) throw new Error(`${res.status} acknowledge alert ${id}`);
}

export async function askAssistant(question: string, history: ChatTurn[]): Promise<AssistantAnswer> {
  const res = await fetch("/api/assistant/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, history }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(typeof data.detail === "string" ? data.detail : `Assistant error (${res.status})`);
  }
  return res.json() as Promise<AssistantAnswer>;
}
