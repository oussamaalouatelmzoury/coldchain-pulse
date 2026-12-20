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

export interface Alert {
  id: number;
  shipment_id: number;
  type: string;
  severity: "critical" | "warning";
  message: string;
  started_at: string;
  resolved_at: string | null;
  acknowledged: boolean;
}

export type LiveEvent =
  | { type: "reading"; shipmentId: number; time: string; lat: number; lng: number; temp: number; doorOpen: boolean }
  | { type: "alert_opened"; id: number; shipmentId: number; alertType: string; severity: Alert["severity"]; message: string; startedAt: string }
  | { type: "alert_resolved"; id: number; shipmentId: number };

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
