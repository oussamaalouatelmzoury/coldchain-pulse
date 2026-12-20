# ColdChain Pulse

Real-time cold-chain monitoring for pharmaceutical shipments across the UAE.
Simulated IoT reefer sensors stream telemetry over MQTT; a FastAPI service stores it in
TimescaleDB, evaluates alert rules (temperature excursion, door open, off-route) and pushes
live updates to a React dashboard over WebSockets.

```
Simulator (Node/TS) ──MQTT──▶ Mosquitto ──▶ FastAPI ingestor ──▶ TimescaleDB
                                               │ rules engine
                                               └──▶ Redis pub/sub ──▶ /ws/live ──▶ React + Leaflet
```

## Stack
- **API:** Python 3.12, FastAPI, SQLAlchemy 2 (async), aiomqtt, Redis
- **Data:** PostgreSQL 16 + TimescaleDB (readings hypertable)
- **Frontend:** React 18 + TypeScript, Vite, React Query, Leaflet
- **IoT:** Node.js + TypeScript simulator, Eclipse Mosquitto
- **Delivery:** Docker Compose, GitHub Actions

## Run it
```bash
cp .env.example .env
docker compose up --build
```
- Dashboard: http://localhost:5173
- API docs: http://localhost:8000/docs

## Tests
```bash
cd apps/api && pip install -r requirements.txt -r requirements-dev.txt && pytest
```

## Roadmap
- [x] Week 1 — simulator → MQTT → API → TimescaleDB, live map, alert rules
- [ ] Week 2 — temperature charts, alert history, AI assistant (LLM tool calling over the API)
- [ ] Week 3 — auth, AWS deployment, load test with 1,000+ devices
