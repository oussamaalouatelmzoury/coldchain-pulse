"""Fixtures for tests that run against a real TimescaleDB."""

import asyncio
import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import engine
from app.main import app
from app.services import ingestor, live
from app.services.rate_limit import limits


async def _reset() -> None:
    # Keep the seeded devices and shipments, start every test with no readings or alerts
    async with engine.begin() as conn:
        await conn.execute(text("TRUNCATE alerts, readings RESTART IDENTITY CASCADE"))


def _token(c: TestClient, email: str, password: str) -> str:
    r = c.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="session")
def client():
    """The real app, signed in as the demo operator."""
    with TestClient(app) as c:
        c.headers["Authorization"] = (
            f"Bearer {_token(c, 'operator@coldchain.demo', 'operator-demo')}"
        )
        yield c


@pytest.fixture(scope="session")
def viewer_headers(client) -> dict:
    return {"Authorization": f"Bearer {_token(client, 'viewer@coldchain.demo', 'viewer-demo')}"}


@pytest.fixture(autouse=True)
def clean(client):
    asyncio.run(_reset())
    limits.reset()


@pytest.fixture
def events(monkeypatch) -> list[dict]:
    """Live events the app publishes, captured instead of sent to Redis."""
    sent: list[dict] = []

    async def publish(event: dict) -> None:
        sent.append(event)

    async def publish_many(batch: list[dict]) -> None:
        sent.extend(batch)

    monkeypatch.setattr(live, "publish", publish)
    monkeypatch.setattr(live, "publish_many", publish_many)
    return sent


@pytest.fixture
def shipment(client) -> dict:
    return client.get("/shipments").json()[0]


@pytest.fixture
def ingest(shipment, events):
    """Feed one telemetry message through the real ingestor, at the start of the route."""
    lat, lng = shipment["route"][0]

    def _ingest(temp: float = 5.0, door: bool = False, seconds_ago: float = 0.0) -> None:
        payload = {
            "deviceId": shipment["deviceSerial"],
            "ts": int((time.time() - seconds_ago) * 1000),
            "lat": lat,
            "lng": lng,
            "temp": temp,
            "doorOpen": door,
            "humidity": 50.0,
        }
        asyncio.run(ingestor.handle(payload))

    return _ingest
