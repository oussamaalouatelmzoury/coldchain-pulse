/**
 * IoT simulator: one virtual reefer sensor per shipment.
 * Moves each truck along its route and publishes telemetry to MQTT,
 * injecting temperature excursions, door openings and detours at random.
 */
import { connect } from "mqtt";

const API_URL = process.env.API_URL ?? "http://localhost:8000";
const MQTT_URL = process.env.MQTT_URL ?? "mqtt://localhost:1883";
const TICK_MS = Number(process.env.TICK_MS ?? 3000);
// The API requires a session: the simulator signs in with the read-only demo account
const SIM_EMAIL = process.env.SIM_EMAIL ?? "viewer@coldchain.demo";
const SIM_PASSWORD = process.env.SIM_PASSWORD ?? "viewer-demo";

type LatLng = [number, number];
interface Shipment { id: number; deviceSerial: string; route: LatLng[] }

interface Truck {
  serial: string;
  route: LatLng[];
  progress: number;          // 0..1 along the route
  speed: number;             // progress per tick
  temp: number;
  excursionTicks: number;    // >0 while a cooling failure is happening
  doorTicks: number;
  detourTicks: number;
}

const rand = (min: number, max: number) => min + Math.random() * (max - min);
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

function positionAt(route: LatLng[], progress: number): LatLng {
  const segs = route.length - 1;
  const x = Math.min(progress, 0.9999) * segs;
  const i = Math.floor(x);
  const f = x - i;
  const [a, b] = [route[i], route[i + 1]];
  return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
}

async function loadShipments(): Promise<Shipment[]> {
  for (;;) {
    try {
      const login = await fetch(`${API_URL}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: SIM_EMAIL, password: SIM_PASSWORD }),
      });
      if (login.ok) {
        const { token } = (await login.json()) as { token: string };
        const res = await fetch(`${API_URL}/shipments`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (res.ok) return (await res.json()) as Shipment[];
      }
    } catch {
      /* API not ready yet */
    }
    console.log("Waiting for API...");
    await sleep(2000);
  }
}

function step(t: Truck) {
  t.progress += t.speed;
  if (t.progress >= 1) t.progress = 0; // loop forever for the demo

  // Random incidents
  if (t.excursionTicks === 0 && Math.random() < 0.002) t.excursionTicks = Math.floor(rand(10, 30));
  if (t.doorTicks === 0 && Math.random() < 0.003) t.doorTicks = Math.floor(rand(2, 6));
  if (t.detourTicks === 0 && Math.random() < 0.001) t.detourTicks = Math.floor(rand(10, 25));

  // Temperature drifts towards 5 °C, or rises during a cooling failure
  const target = t.excursionTicks > 0 ? 11 : 5;
  t.temp += (target - t.temp) * 0.15 + rand(-0.15, 0.15);

  let [lat, lng] = positionAt(t.route, t.progress);
  if (t.detourTicks > 0) { lat += 0.04; lng += 0.04; } // ~5 km off route

  const msg = {
    deviceId: t.serial,
    ts: Date.now(),
    lat, lng,
    temp: Number(t.temp.toFixed(2)),
    humidity: Number(rand(55, 70).toFixed(1)),
    doorOpen: t.doorTicks > 0,
  };

  t.excursionTicks = Math.max(0, t.excursionTicks - 1);
  t.doorTicks = Math.max(0, t.doorTicks - 1);
  t.detourTicks = Math.max(0, t.detourTicks - 1);
  return msg;
}

async function main() {
  const shipments = await loadShipments();
  const trucks: Truck[] = shipments.map((s) => ({
    serial: s.deviceSerial,
    route: s.route,
    progress: Math.random(),
    speed: rand(0.002, 0.005),
    temp: rand(4, 6),
    excursionTicks: 0, doorTicks: 0, detourTicks: 0,
  }));

  const client = connect(MQTT_URL, { reconnectPeriod: 2000 });
  client.on("connect", () => console.log(`Connected to ${MQTT_URL}, simulating ${trucks.length} devices`));
  client.on("error", (e) => console.error("MQTT error:", e.message));

  setInterval(() => {
    if (!client.connected) return;
    for (const t of trucks) {
      client.publish(`sensor/${t.serial}/telemetry`, JSON.stringify(step(t)), { qos: 0 });
    }
  }, TICK_MS);
}

main();
