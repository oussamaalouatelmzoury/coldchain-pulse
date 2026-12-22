import { API_URL } from "./config";
import { getToken, type Session } from "./session";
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

/** fetch with the session token; a 401 signs the user out everywhere. */
async function authFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`${API_URL}${path}`, { ...init, headers });
  if (res.status === 401) window.dispatchEvent(new Event("auth:expired"));
  return res;
}

async function errorMessage(res: Response, fallback: string) {
  const data = await res.json().catch(() => ({}));
  return typeof data.detail === "string" ? data.detail : fallback;
}

async function get<T>(path: string): Promise<T> {
  const res = await authFetch(path);
  if (!res.ok) throw new Error(`${res.status} ${path}`);
  return res.json() as Promise<T>;
}

async function getPage<T>(path: string): Promise<Page<T>> {
  const res = await authFetch(path);
  if (!res.ok) throw new Error(`${res.status} ${path}`);
  return { items: (await res.json()) as T[], total: Number(res.headers.get("X-Total-Count") ?? 0) };
}

export async function login(email: string, password: string): Promise<Session> {
  const res = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) throw new Error(await errorMessage(res, "Could not sign in"));
  return res.json() as Promise<Session>;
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
  const res = await authFetch(`/alerts/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ acknowledged: true }),
  });
  if (!res.ok) throw new Error(await errorMessage(res, `Could not acknowledge alert ${id}`));
}

export async function askAssistant(question: string, history: ChatTurn[]): Promise<AssistantAnswer> {
  const res = await authFetch("/assistant/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, history }),
  });
  if (!res.ok) throw new Error(await errorMessage(res, `Assistant error (${res.status})`));
  return res.json() as Promise<AssistantAnswer>;
}
