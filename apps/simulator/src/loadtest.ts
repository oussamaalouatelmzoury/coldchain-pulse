/**
 * Load test: N virtual reefer sensors publish telemetry over MQTT while a WebSocket client
 * measures end-to-end latency: MQTT -> ingestor -> rules -> TimescaleDB -> Redis -> WebSocket.
 *
 *   DEVICES=1000 INTERVAL_MS=1000 DURATION_S=60 npm run loadtest
 */
import { connect } from "mqtt";

const API_URL = process.env.API_URL ?? "http://localhost:8000";
const MQTT_URL = process.env.MQTT_URL ?? "mqtt://localhost:1883";
const DEVICES = Number(process.env.DEVICES ?? 1000);
const INTERVAL_MS = Number(process.env.INTERVAL_MS ?? 5000); // per device
const DURATION_S = Number(process.env.DURATION_S ?? 60);
const WARMUP_S = 5; // not measured
const DRAIN_S = 20; // max wait for in-flight messages at the end
const TICK_MS = 100; // devices are spread evenly across each interval

type LatLng = [number, number];
interface Shipment { id: number; deviceSerial: string; route: LatLng[] }

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

async function login(): Promise<string> {
  const res = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: "viewer@coldchain.demo", password: "viewer-demo" }),
  });
  if (!res.ok) throw new Error(`Login failed: ${res.status}`);
  return ((await res.json()) as { token: string }).token;
}

// The API sends datetimes as "2026-12-22 08:00:00.123000+00:00": round to the millisecond
function parseTime(s: string): number {
  const m = /^(.+?)(?:\.(\d+))?([+-]\d\d:\d\d|Z)$/.exec(s.replace(" ", "T"));
  if (!m) return NaN;
  const frac = m[2] ? Number(`0.${m[2]}`) * 1000 : 0;
  return Date.parse(m[1] + m[3]) + Math.round(frac);
}

const percentile = (sorted: number[], p: number) =>
  sorted.length ? sorted[Math.min(sorted.length - 1, Math.floor((p / 100) * sorted.length))] : NaN;

const fmt = (n: number) => Math.round(n).toLocaleString("en-US");

async function main() {
  const token = await login();
  const res = await fetch(`${API_URL}/shipments`, { headers: { Authorization: `Bearer ${token}` } });
  const shipments = (await res.json()) as Shipment[];
  if (shipments.length < DEVICES) {
    throw new Error(`Only ${shipments.length} shipments seeded: start the API with SHIPMENTS>=${DEVICES}`);
  }
  const devices = shipments.slice(0, DEVICES);

  const sent = new Map<string, number>(); // "shipmentId:ts" -> publish time
  const latencies: number[] = [];
  let published = 0;
  let received = 0;
  let measuring = false;
  let measureStart = 0;
  let lastReceived = 0;

  const ws = new WebSocket(`${API_URL.replace(/^http/, "ws")}/ws/live?token=${encodeURIComponent(token)}`);
  await new Promise<void>((resolve, reject) => {
    ws.onopen = () => resolve();
    ws.onerror = () => reject(new Error("WebSocket connection failed"));
  });
  ws.onmessage = (msg) => {
    const e = JSON.parse(String(msg.data));
    if (e.type !== "reading") return;
    const key = `${e.shipmentId}:${parseTime(e.time)}`;
    const at = sent.get(key);
    if (at === undefined) return;
    sent.delete(key);
    received++;
    lastReceived = Date.now();
    latencies.push(lastReceived - at);
  };

  const mqtt = connect(MQTT_URL);
  await new Promise<void>((resolve) => mqtt.once("connect", () => resolve()));

  const rate = (DEVICES * 1000) / INTERVAL_MS;
  console.log(`${fmt(DEVICES)} devices, one reading every ${INTERVAL_MS / 1000} s each = ${fmt(rate)} msg/s`);
  console.log(`Warm-up ${WARMUP_S} s, then measuring for ${DURATION_S} s…`);

  const slices = Math.max(1, Math.round(INTERVAL_MS / TICK_MS));
  const started = Date.now();
  let tick = 0;
  const timer = setInterval(() => {
    if (!measuring && Date.now() - started >= WARMUP_S * 1000) {
      measuring = true;
      measureStart = Date.now();
    }
    const slice = tick % slices;
    const step = Math.floor(tick / slices);
    tick++;
    for (let i = slice; i < devices.length; i += slices) {
      const d = devices[i];
      const [lat, lng] = d.route[step % d.route.length]; // on the route: no off-route alerts
      const ts = Date.now();
      const payload = {
        deviceId: d.deviceSerial,
        ts,
        lat,
        lng,
        temp: Number((5 + Math.random() * 0.6 - 0.3).toFixed(2)),
        humidity: 60,
        doorOpen: false,
      };
      mqtt.publish(`sensor/${d.deviceSerial}/telemetry`, JSON.stringify(payload), { qos: 0 });
      if (measuring) {
        sent.set(`${d.id}:${ts}`, ts);
        published++;
      }
    }
  }, TICK_MS);

  await sleep((WARMUP_S + DURATION_S) * 1000);
  clearInterval(timer);

  // Let the pipeline finish what is in flight
  const drainUntil = Date.now() + DRAIN_S * 1000;
  while (sent.size > 0 && Date.now() < drainUntil) await sleep(250);

  mqtt.end();
  ws.close();

  latencies.sort((a, b) => a - b);
  const elapsed = Math.max(1, (lastReceived - measureStart) / 1000);
  const delivered = published ? (received / published) * 100 : 0;

  console.log("");
  console.log(`Published   ${fmt(published)} readings (${fmt(published / DURATION_S)} msg/s)`);
  console.log(`Delivered   ${fmt(received)} (${delivered.toFixed(2)} %)`);
  console.log(`Throughput  ${fmt(received / elapsed)} msg/s end to end`);
  console.log(
    `Latency     p50 ${fmt(percentile(latencies, 50))} ms · p95 ${fmt(percentile(latencies, 95))} ms · ` +
      `p99 ${fmt(percentile(latencies, 99))} ms · max ${fmt(latencies.at(-1) ?? NaN)} ms`,
  );
  console.log("");
  console.log("README row:");
  console.log(
    `| ${fmt(DEVICES)} | ${INTERVAL_MS / 1000} s | ${fmt(rate)} msg/s | ${delivered.toFixed(1)} % | ` +
      `${fmt(percentile(latencies, 50))} ms | ${fmt(percentile(latencies, 95))} ms | ${fmt(percentile(latencies, 99))} ms |`,
  );
}

main().catch((e) => {
  console.error(e instanceof Error ? e.message : e);
  process.exit(1);
});
