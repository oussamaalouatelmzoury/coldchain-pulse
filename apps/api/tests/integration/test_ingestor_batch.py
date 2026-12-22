import asyncio
import time

from app.services import ingestor


def _message(shipment: dict, offset_ms: int, temp: float) -> dict:
    lat, lng = shipment["route"][0]
    return {
        "deviceId": shipment["deviceSerial"],
        "ts": int(time.time() * 1000) + offset_ms,
        "lat": lat,
        "lng": lng,
        "temp": temp,
        "doorOpen": False,
        "humidity": 50.0,
    }


def test_a_batch_keeps_per_device_order(client, shipment, events):
    batch = [_message(shipment, 0, 5.0), _message(shipment, 1, 9.5), _message(shipment, 2, 5.0)]
    asyncio.run(ingestor.handle_batch(batch))

    assert [e["type"] for e in events] == [
        "reading",
        "reading",
        "alert_opened",
        "reading",
        "alert_resolved",
    ]
    alerts = client.get("/alerts?status=all&hours=1").json()
    assert len(alerts) == 1
    assert alerts[0]["resolved_at"] is not None
    assert client.get("/kpis?hours=1").json()["readings"] == 3


def test_unknown_devices_and_malformed_readings_are_skipped(client, shipment, events):
    good = _message(shipment, 0, 5.0)
    asyncio.run(
        ingestor.handle_batch([{"deviceId": "RF-NOPE", "ts": 0}, {**good, "temp": "hot"}, good])
    )
    assert [e["type"] for e in events] == ["reading"]
