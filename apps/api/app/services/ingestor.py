"""MQTT -> rules -> TimescaleDB -> Redis. Runs as a background task inside the API.

Messages are processed in adaptive micro-batches: whatever arrived while the previous batch
was being written goes into the next one. Under low load a batch is a single message (no
added latency); under high load one transaction and one Redis round trip carry hundreds.
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime

import aiomqtt
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db import SessionLocal
from app.models import Alert, Device, Reading, Shipment
from app.services import live, rules

log = logging.getLogger("ingestor")
TOPIC = "sensor/+/telemetry"
BATCH_MAX = 1000
QUEUE_MAX = 50_000


@dataclass(frozen=True)
class Target:
    """Where a device's readings go, and the limits its shipment must respect."""

    device_id: int
    shipment_id: int
    limits: rules.Limits


# Devices and shipments don't change while the API runs: look each one up only once
_targets: dict[str, Target] = {}


async def _resolve_targets(s: AsyncSession, serials: set[str]) -> None:
    missing = serials - _targets.keys()
    if not missing:
        return
    rows = await s.execute(
        select(
            Device.id,
            Device.serial,
            Shipment.id,
            Shipment.temp_min,
            Shipment.temp_max,
            Shipment.route,
        )
        .join(Shipment, Shipment.device_id == Device.id)
        .where(Device.serial.in_(missing))
    )
    for device_id, serial, shipment_id, temp_min, temp_max, route in rows:
        limits = rules.Limits(temp_min, temp_max, route, settings.off_route_km)
        _targets[serial] = Target(device_id, shipment_id, limits)


def _parse(payload: dict) -> tuple[datetime, rules.Telemetry, float] | None:
    try:
        ts = datetime.fromtimestamp(payload["ts"] / 1000, tz=UTC)
        t = rules.Telemetry(
            lat=float(payload["lat"]),
            lng=float(payload["lng"]),
            temp=float(payload["temp"]),
            door_open=bool(payload["doorOpen"]),
        )
        return ts, t, float(payload.get("humidity", 0.0))
    except (KeyError, TypeError, ValueError):
        return None


async def handle_batch(payloads: list[dict]) -> None:
    """Store readings, open/resolve alerts and publish live events, in arrival order."""
    async with SessionLocal() as s:
        await _resolve_targets(s, {str(p.get("deviceId")) for p in payloads})

        items: list[tuple[Target, datetime, rules.Telemetry, float]] = []
        for p in payloads:
            target = _targets.get(str(p.get("deviceId")))
            if target is None:
                continue  # unknown device
            parsed = _parse(p)
            if parsed is None:
                log.warning("Skipping a malformed reading from %s", p.get("deviceId"))
                continue
            ts, t, humidity = parsed
            items.append((target, ts, t, humidity))
        if not items:
            return

        shipment_ids = {target.shipment_id for target, *_ in items}
        open_alerts = await s.scalars(
            select(Alert).where(Alert.shipment_id.in_(shipment_ids), Alert.resolved_at.is_(None))
        )
        current: dict[int, dict[str, Alert]] = defaultdict(dict)
        for a in open_alerts:
            current[a.shipment_id][a.type] = a

        readings: list[dict] = []
        last_seen: dict[int, datetime] = {}
        steps: list[tuple[int, datetime, rules.Telemetry, list[Alert], list[Alert]]] = []

        # Rules run in arrival order, so a device seen twice in one batch stays consistent
        for target, ts, t, humidity in items:
            readings.append(
                {
                    "time": ts,
                    "device_id": target.device_id,
                    "lat": t.lat,
                    "lng": t.lng,
                    "temp": t.temp,
                    "humidity": humidity,
                    "door_open": t.door_open,
                }
            )
            last_seen[target.device_id] = ts

            alerts = current[target.shipment_id]
            to_open, to_resolve = rules.diff_alerts(
                set(alerts), rules.active_conditions(t, target.limits)
            )
            resolved = []
            for kind in to_resolve:
                a = alerts.pop(kind)
                a.resolved_at = ts
                resolved.append(a)
            opened = [
                Alert(
                    shipment_id=target.shipment_id,
                    type=kind,
                    severity=rules.SEVERITY[kind],
                    message=rules.describe(kind, t, target.limits),
                    started_at=ts,
                )
                for kind in to_open
            ]
            for a in opened:
                alerts[a.type] = a
            s.add_all(opened)
            steps.append((target.shipment_id, ts, t, resolved, opened))

        # One bulk insert, one bulk update, one commit for the whole batch
        await s.execute(insert(Reading).on_conflict_do_nothing(), readings)
        await s.execute(
            update(Device), [{"id": i, "last_seen": seen} for i, seen in last_seen.items()]
        )
        await s.commit()

    events: list[dict] = []
    for shipment_id, ts, t, resolved, opened in steps:
        events.append(
            {
                "type": "reading",
                "shipmentId": shipment_id,
                "time": ts,
                "lat": t.lat,
                "lng": t.lng,
                "temp": t.temp,
                "doorOpen": t.door_open,
            }
        )
        events += [
            {"type": "alert_resolved", "id": a.id, "shipmentId": shipment_id} for a in resolved
        ]
        events += [
            {
                "type": "alert_opened",
                "id": a.id,
                "shipmentId": shipment_id,
                "alertType": a.type,
                "severity": a.severity,
                "message": a.message,
                "startedAt": a.started_at,
            }
            for a in opened
        ]
    await live.publish_many(events)


async def handle(payload: dict) -> None:
    await handle_batch([payload])


async def _consume(queue: asyncio.Queue[dict]) -> None:
    while True:
        batch = [await queue.get()]
        while len(batch) < BATCH_MAX and not queue.empty():
            batch.append(queue.get_nowait())
        try:
            await handle_batch(batch)
        except Exception:  # one bad batch must not kill the ingestor
            log.exception("Failed to process a batch of %d readings", len(batch))


async def run() -> None:
    queue: asyncio.Queue[dict] = asyncio.Queue(maxsize=QUEUE_MAX)
    consumer = asyncio.create_task(_consume(queue))
    try:
        while True:
            try:
                async with aiomqtt.Client(settings.mqtt_host, settings.mqtt_port) as client:
                    await client.subscribe(TOPIC)
                    log.info("Subscribed to %s", TOPIC)
                    async for msg in client.messages:
                        try:
                            data = json.loads(msg.payload)
                        except ValueError:
                            log.warning("Invalid JSON on %s", msg.topic)
                            continue
                        if not isinstance(data, dict):
                            continue
                        try:
                            queue.put_nowait(data)
                        except asyncio.QueueFull:
                            log.warning("Ingest queue full: dropping a reading")
            except aiomqtt.MqttError as e:
                log.warning("MQTT connection lost (%s); retrying in 3s", e)
                await asyncio.sleep(3)
    finally:
        consumer.cancel()
