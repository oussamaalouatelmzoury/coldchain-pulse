# ColdChain Pulse

[![CI](https://github.com/oussamaalouatelmzoury/coldchain-pulse/actions/workflows/ci.yml/badge.svg)](https://github.com/oussamaalouatelmzoury/coldchain-pulse/actions/workflows/ci.yml)
[![Deploy](https://github.com/oussamaalouatelmzoury/coldchain-pulse/actions/workflows/pages.yml/badge.svg)](https://github.com/oussamaalouatelmzoury/coldchain-pulse/actions/workflows/pages.yml)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![TimescaleDB](https://img.shields.io/badge/TimescaleDB-Postgres-FDB515?logo=postgresql&logoColor=black)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Real-time cold-chain monitoring for pharmaceutical shipments across the UAE.**

Simulated IoT reefer sensors stream telemetry over MQTT. A FastAPI service stores it in TimescaleDB,
evaluates alert rules in real time and pushes live updates to a React dashboard over WebSockets.
An AI assistant answers questions about the fleet by calling the API's own read-only tools.

**Load-tested at 2,000 devices × 1 reading/s: 100 % delivered, 35 ms p50 end to end.**

### [▶ Live demo](https://oussamaalouatelmzoury.github.io/coldchain-pulse/)

Sign in with a demo account, no registration needed:

| Role | Can do |
|---|---|
| **Operator** | Everything: live map, charts, KPIs, acknowledge alerts, AI assistant |
| **Viewer** | Read only |

> The demo API runs on a free tier that sleeps when idle. The first visit can take up to a minute while it wakes up.

![ColdChain Pulse demo](docs/demo.gif)

---

## Features

- **Live fleet map.** Trucks move across the UAE in real time, from Jebel Ali Port, DXB Cargo Village and KEZAD to hospitals in all seven emirates. The vector basemap has **English and Arabic labels**, including right-to-left text.
- **Rules engine.** Detects three conditions as each reading arrives:
  - **Temperature excursion** (outside 2–8 °C, critical)
  - **Door open** (warning)
  - **Off-route**, more than 2 km from the planned route (warning)

  Alerts open and resolve automatically.
- **Temperature charts.** Server-side downsampling with TimescaleDB `time_bucket`, so any time window returns about 120 points. The safe range is drawn as a band.
- **Alert history.** Filter by type and time window, with totals and stats per type. Operators can acknowledge alerts, and the change reaches every open dashboard instantly.
- **Fleet KPIs.** Time in range, readings, alerts, excursions and mean time to resolution.
- **AI assistant.** Ask in plain language: *"Which shipments to Dubai have open alerts?"* The model calls read-only, bounded tools (`list_shipments`, `get_alerts`, `get_temperature_summary`, `get_fleet_kpis`) instead of guessing. It retries on overload and falls back to a second model, and works with any OpenAI-compatible API (Gemini by default).
- **Authentication and roles.** JWT (HS256) sessions and Argon2id password hashing, with a constant-time response for unknown users. Viewers can read; operators can also act. The WebSocket requires a valid token.
- **Abuse protection.** The assistant is rate-limited per user (5 per minute) and globally (200 per day), to protect the LLM quota.
- **Data retention.** Telemetry older than 24 h is purged hourly in production, so the free database tier never fills up.
- **Built for scale.** Handles 2,000 devices at one reading per second each with a p50 end-to-end latency of 35 ms (see [Performance](#performance)).

## Architecture

```mermaid
flowchart LR
    SIM["IoT simulator<br/>Node.js + TypeScript"] -- "MQTT<br/>sensor/+/telemetry" --> MQ[(Mosquitto)]
    MQ --> ING["Ingestor<br/>micro-batches + rules"]
    subgraph API["FastAPI"]
        ING
        REST["REST API<br/>JWT + roles"]
        WS["/ws/live"]
        AI["AI assistant<br/>tool calling"]
    end
    ING --> DB[(TimescaleDB<br/>readings hypertable)]
    ING -- "pub/sub" --> RD[(Redis)]
    RD --> WS
    REST --> DB
    AI --> REST
    AI -. "OpenAI-compatible API" .-> LLM["Gemini"]
    WS -- "live events" --> WEB["React dashboard<br/>React Query + Leaflet"]
    REST -- "HTTPS" --> WEB
```

**How a reading flows:**

1. The simulator publishes a telemetry message for each device every few seconds.
2. The ingestor groups whatever has arrived into a micro-batch. For each reading, in arrival order, it matches the device to its shipment and compares the open alerts with the active conditions. It writes the whole batch, and opens and resolves alerts, in a single transaction.
3. The batch's events are published on Redis in one round trip. Every API replica fans them out to its WebSocket clients.
4. The dashboard patches the React Query cache in place, so there is no refetching and no flicker.

### Design decisions

| Decision | Why |
|---|---|
| MQTT between devices and the API | The standard protocol for constrained IoT devices, decoupled from the API's lifecycle |
| TimescaleDB instead of plain Postgres | Time-series hypertables and `time_bucket` downsampling with plain SQL and the same driver |
| Adaptive micro-batching in the ingestor | One transaction per batch instead of per message, without adding latency under low load |
| Redis pub/sub for live events | Lets the API scale to several replicas without sticky sessions |
| Alert state diffing (`diff_alerts`) | Rules are pure functions, so they are unit-tested without a database |
| LLM with tools, not SQL generation | The model can only call bounded, read-only functions: no injection, no hallucinated numbers |
| Stateless JWT | The API validates sessions without a database lookup |

## Tech stack

| Layer | Technology |
|---|---|
| API | Python 3.13, FastAPI, SQLAlchemy 2 (async), asyncpg, aiomqtt, Pydantic Settings |
| Data | PostgreSQL + TimescaleDB, Redis |
| Auth | PyJWT (HS256), argon2-cffi (Argon2id) |
| AI | OpenAI-compatible chat completions with tool calling (Gemini), httpx |
| Frontend | React 18, TypeScript, Vite, TanStack Query, Leaflet + MapLibre GL, Recharts |
| IoT | Node.js 22 + TypeScript simulator, Eclipse Mosquitto |
| Quality | pytest (unit and integration against a real TimescaleDB), Ruff, `tsc --strict`, end-to-end load test |
| Delivery | Docker Compose, GitHub Actions, Render, Neon, GitHub Pages |

## Run it locally

Requirements: Docker and Docker Compose.

```bash
git clone https://github.com/oussamaalouatelmzoury/coldchain-pulse.git
cd coldchain-pulse
cp .env.example .env        # optional: add LLM_API_KEY to enable the assistant
docker compose up --build
```

| Service | URL |
|---|---|
| Dashboard | http://localhost:5173 |
| API docs (OpenAPI) | http://localhost:8000/docs |
| Postgres / TimescaleDB | `localhost:5435` |
| MQTT | `localhost:1883` |

The AI assistant needs an API key from any OpenAI-compatible provider. Gemini has a free tier: create a key at [Google AI Studio](https://aistudio.google.com) and set `LLM_API_KEY` in `.env`.

## Tests

The suite has 69 tests: unit tests for the rules engine, series, KPIs, auth, the rate limiter and the assistant (with a fake LLM), plus integration tests that run the real app against TimescaleDB, including batched ingestion.

```bash
docker compose up -d db
docker compose exec db createdb -U coldchain coldchain_test

cd apps/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
TEST_DATABASE_URL=postgresql+asyncpg://coldchain:coldchain@localhost:5435/coldchain_test pytest -q
```

Integration tests only run against a database whose name ends in `_test`, and are skipped when `TEST_DATABASE_URL` is not set. CI runs everything against a TimescaleDB service container on every push and pull request.

## Performance

Load-tested with up to **2,000 simulated devices** sending one reading per second each, measured
**end to end**: MQTT → ingestor → rules engine → TimescaleDB → Redis → WebSocket client.

| Devices | Interval | Load | Delivered | p50 | p95 | p99 |
|---|---|---|---|---|---|---|
| 1,000 | 5 s | 200 msg/s | 100 % | 15 ms | 32 ms | 47 ms |
| 1,000 | 1 s | 1,000 msg/s | 100 % | 25 ms | 36 ms | 57 ms |
| 2,000 | 1 s | 2,000 msg/s | 100 % | 35 ms | 70 ms | 211 ms |

At 2,000 msg/s the API uses about 24 % of one CPU core and TimescaleDB about 26 %, on a single API process.

### What made the difference

The first version processed each MQTT message on its own: two queries, an insert, an update,
a commit and a Redis publish per reading. It saturated at about 750 msg/s, with queues building
up and latency climbing to tens of seconds.

The ingestor now works in **adaptive micro-batches**. Whatever arrived while the previous batch was
being written goes into the next one, so under low load a batch is a single message (no added
latency) and under high load one transaction carries hundreds of readings:

- device and shipment lookups are cached in memory;
- one query loads the open alerts for the whole batch;
- readings are written with one bulk `INSERT … ON CONFLICT DO NOTHING`;
- live events go to Redis in one pipelined round trip;
- rules still run in arrival order, so a device that appears twice in a batch stays consistent.

| Load | Before: delivered / p50 | After: delivered / p50 |
|---|---|---|
| 1,000 msg/s | 99.8 % / 10.9 s | **100 % / 25 ms** |
| 2,000 msg/s | 42.8 % / 30.7 s | **100 % / 35 ms** |

### Run the load test

```bash
docker compose up -d db
docker compose exec db createdb -U coldchain coldchain_load
docker compose -f docker-compose.yml -f docker-compose.load.yml up -d --build

cd apps/simulator && npm ci
API_URL=http://localhost:8001 DEVICES=2000 INTERVAL_MS=1000 DURATION_S=60 npm run loadtest
```

The load profile uses its own database with 2,000 shipments and exposes the API on port 8001.
Results above were measured on a MacBook (Apple Silicon) with Docker Desktop.

## API

| Method | Endpoint | Access |
|---|---|---|
| `POST` | `/auth/login` | Public |
| `GET` | `/auth/me` | Signed in |
| `GET` | `/shipments`, `/shipments/{id}` | Signed in |
| `GET` | `/shipments/{id}/temperature?minutes=` | Signed in |
| `GET` | `/alerts?status=&type=&hours=` (returns `X-Total-Count`) | Signed in |
| `GET` | `/alerts/stats?hours=` | Signed in |
| `PATCH` | `/alerts/{id}` | Operator |
| `GET` | `/kpis?hours=` | Signed in |
| `POST` | `/assistant/ask` | Operator, rate-limited |
| `WS` | `/ws/live?token=` | Signed in |

Full interactive docs are at `/docs`.

## Deployment

The live demo runs entirely on free tiers:

| Part | Where |
|---|---|
| Dashboard | GitHub Pages, built by GitHub Actions |
| API, ingestor, simulator, Mosquitto and Redis | One Docker web service on Render ([`Dockerfile.render`](Dockerfile.render)) |
| Database | Neon (Postgres 18 + TimescaleDB) |

Render's free tier has no background workers, so a single container runs the whole backend. Mosquitto and Redis only listen on localhost. In a production setup each would be a separate managed service (for example AWS IoT Core, ElastiCache and Timescale Cloud) and the API would scale horizontally, which the Redis fan-out already supports.

## Project structure

```
apps/
  api/          FastAPI service: routers, rules engine, ingestor, assistant, tests
  simulator/    IoT reefer sensor simulator and load test (Node.js + TypeScript)
  web/          React dashboard
infra/          Mosquitto config and the Render start script
.github/        CI and GitHub Pages workflows
```

## Roadmap

- [x] Simulator → MQTT → API → TimescaleDB, live map, alert rules
- [x] Temperature charts, alert history, KPIs, bilingual map
- [x] AI assistant with tool calling
- [x] Authentication and roles, rate limiting
- [x] Free cloud deployment
- [x] Load test with 2,000 simulated devices, and batched ingestion
- [ ] Shipment reports export (PDF)

## License

[MIT](LICENSE) © Oussama Alouat El Mzoury