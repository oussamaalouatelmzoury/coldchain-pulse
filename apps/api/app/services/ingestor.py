"""MQTT -> rules -> TimescaleDB -> Redis. Runs as a background task inside the API."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone

import aiomqtt
from sqlalchemy import select

from app.core.config import settings
from app.db import SessionLocal
from app.models import Alert, Device, Reading, Shipment
from app.services import live, rules

log = logging.getLogger("ingestor")
TOPIC = "sensor/+/telemetry"


async def handle(payload: dict) -> None:
    async with SessionLocal() as s:
        row = (
            await s.execute(
                select(Device, Shipment)
                .join(Shipment, Shipment.device_id == Device.id)
                .where(Device.serial == payload["deviceId"])
            )
        ).first()
        if row is None:
            return
        device, shipment = row
        ts = datetime.fromtimestamp(payload["ts"] / 1000, tz=timezone.utc)
        t = rules.Telemetry(
            lat=payload["lat"],
            lng=payload["lng"],
            temp=payload["temp"],
            door_open=payload["doorOpen"],
        )
        limits = rules.Limits(
            shipment.temp_min, shipment.temp_max, shipment.route, settings.off_route_km
        )

        s.add(
            Reading(
                time=ts,
                device_id=device.id,
                lat=t.lat,
                lng=t.lng,
                temp=t.temp,
                humidity=payload.get("humidity", 0.0),
                door_open=t.door_open,
            )
        )
        device.last_seen = ts

        open_alerts = (
            await s.scalars(
                select(Alert).where(Alert.shipment_id == shipment.id, Alert.resolved_at.is_(None))
            )
        ).all()
        to_open, to_resolve = rules.diff_alerts(
            {a.type for a in open_alerts}, rules.active_conditions(t, limits)
        )
        events = []
        for a in open_alerts:
            if a.type in to_resolve:
                a.resolved_at = ts
                events.append({"type": "alert_resolved", "id": a.id, "shipmentId": shipment.id})
        new = [
            Alert(
                shipment_id=shipment.id,
                type=kind,
                severity=rules.SEVERITY[kind],
                message=rules.describe(kind, t, limits),
                started_at=ts,
            )
            for kind in to_open
        ]
        s.add_all(new)
        await s.commit()

    for a in new:
        events.append(
            {
                "type": "alert_opened",
                "id": a.id,
                "shipmentId": shipment.id,
                "alertType": a.type,
                "severity": a.severity,
                "message": a.message,
                "startedAt": a.started_at,
            }
        )
    await live.publish(
        {
            "type": "reading",
            "shipmentId": shipment.id,
            "time": ts,
            "lat": t.lat,
            "lng": t.lng,
            "temp": t.temp,
            "doorOpen": t.door_open,
        }
    )
    for e in events:
        await live.publish(e)


async def run() -> None:
    while True:
        try:
            async with aiomqtt.Client(settings.mqtt_host, settings.mqtt_port) as client:
                await client.subscribe(TOPIC)
                log.info("Subscribed to %s", TOPIC)
                async for msg in client.messages:
                    try:
                        await handle(json.loads(msg.payload))
                    except Exception:  # one bad message must not kill the ingestor
                        log.exception("Failed to process message on %s", msg.topic)
        except aiomqtt.MqttError as e:
            log.warning("MQTT connection lost (%s); retrying in 3s", e)
            await asyncio.sleep(3)
