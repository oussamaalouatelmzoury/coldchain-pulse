export type LatLng = [number, number];

export interface LastReading {
  time: string;
  lat: number;
  lng: number;
  temp: number;
  doorOpen: boolean;
}

export interface Shipment {
  id: number;
  deviceSerial: string;
  product: string;
  origin: string;
  destination: string;
  route: LatLng[];
  tempMin: number;
  tempMax: number;
  status: string;
  openAlerts: number;
  last: LastReading | null;
}

export type AlertType = "TEMP_EXCURSION" | "DOOR_OPEN" | "OFF_ROUTE";

export interface Alert {
  id: number;
  shipment_id: number;
  type: string;
  severity: "critical" | "warning";
  message: string;
  started_at: string;
  resolved_at: string | null;
  acknowledged: boolean;
  duration_seconds?: number;
}

export interface AlertStats {
  hours: number;
  total: number;
  open: number;
  byType: Record<string, number>;
  meanResolutionSeconds: number | null;
}

export interface Page<T> {
  items: T[];
  total: number;
}

export interface TemperaturePoint {
  time: string;
  avg: number;
  min: number;
  max: number;
  doorOpen: boolean;
}

export interface TemperatureSeries {
  tempMin: number;
  tempMax: number;
  bucketSeconds: number;
  points: TemperaturePoint[];
}

export interface Kpis {
  hours: number;
  timeInRangePct: number | null;
  readings: number;
  alerts: number;
  excursions: number;
  meanResolutionSeconds: number | null;
}

export interface ChatTurn {
  role: "user" | "assistant";
  content: string;
}

export interface AssistantAnswer {
  answer: string;
  toolCalls: { name: string; arguments: Record<string, unknown> }[];
}

export type LiveEvent =
  | { type: "reading"; shipmentId: number; time: string; lat: number; lng: number; temp: number; doorOpen: boolean }
  | { type: "alert_opened"; id: number; shipmentId: number; alertType: string; severity: Alert["severity"]; message: string; startedAt: string }
  | { type: "alert_resolved"; id: number; shipmentId: number }
  | { type: "alert_acknowledged"; id: number; shipmentId: number; acknowledged: boolean };
