"""Fixtures for tests that run against a real TimescaleDB."""

import asyncio
import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import engine
from app.main import app
from app.services import ingestor, live


async def _reset() -> None:
    # Keep the seeded devices and shipments, start every test with no readings or alerts
    async with engine.begin() as conn:
        await conn.execute(text("TRUNCATE alerts, readings RESTART IDENTITY CASCADE"))


@pytest.fixture(scope="session")
def client():
    """The real app: creates the tables, the hypertable and the seed data on startup."""
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def clean(client):
    asyncio.run(_reset())


@pytest.fixture
def events(monkeypatch) -> list[dict]:
    """Live events the app publishes, captured instead of sent to Redis."""
    sent: list[dict] = []

    async def publish(event: dict) -> None:
        sent.append(event)

    monkeypatch.setattr(live, "publish", publish)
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
