"""Telemetry in, alerts and API responses out, against a real TimescaleDB."""


def test_seeded_shipments(client):
    shipments = client.get("/shipments").json()
    assert len(shipments) == 5
    assert all(s["route"] and s["last"] is None for s in shipments)


def test_reading_is_stored_and_published(client, shipment, ingest, events):
    ingest(temp=5.2)

    latest = next(s for s in client.get("/shipments").json() if s["id"] == shipment["id"])
    assert latest["last"]["temp"] == 5.2
    assert [e["type"] for e in events] == ["reading"]
    assert client.get("/alerts?status=open").json() == []


def test_excursion_opens_and_then_resolves_an_alert(client, shipment, ingest, events):
    ingest(temp=9.5, seconds_ago=120)
    opened = client.get("/alerts?status=open").json()
    assert [a["type"] for a in opened] == ["TEMP_EXCURSION"]
    assert opened[0]["shipment_id"] == shipment["id"]

    ingest(temp=5.0)
    assert client.get("/alerts?status=open").json() == []
    resolved = client.get("/alerts?status=resolved").json()
    assert len(resolved) == 1
    assert 115 <= resolved[0]["duration_seconds"] <= 125

    assert [e["type"] for e in events] == ["reading", "alert_opened", "reading", "alert_resolved"]


def test_acknowledging_an_alert_is_broadcast(client, ingest, events):
    ingest(door=True)
    alert = client.get("/alerts?status=open").json()[0]
    assert alert["type"] == "DOOR_OPEN"
    assert alert["acknowledged"] is False

    r = client.patch(f"/alerts/{alert['id']}", json={"acknowledged": True})
    assert r.status_code == 200
    assert r.json()["acknowledged"] is True
    assert events[-1] == {
        "type": "alert_acknowledged",
        "id": alert["id"],
        "shipmentId": alert["shipment_id"],
        "acknowledged": True,
    }
    assert client.patch("/alerts/999999", json={"acknowledged": True}).status_code == 404


def test_alert_filters_total_count_and_stats(client, ingest):
    ingest(temp=9.5, door=True)  # opens TEMP_EXCURSION and DOOR_OPEN

    r = client.get("/alerts?status=all&type=DOOR_OPEN")
    assert r.headers["x-total-count"] == "1"
    assert [a["type"] for a in r.json()] == ["DOOR_OPEN"]

    stats = client.get("/alerts/stats?hours=24").json()
    assert stats["total"] == 2
    assert stats["open"] == 2
    assert stats["byType"] == {"TEMP_EXCURSION": 1, "DOOR_OPEN": 1}

    assert client.get("/alerts?type=NOT_A_TYPE").status_code == 422


def test_temperature_series_is_downsampled(client, shipment, ingest):
    for i, temp in enumerate([4.0, 6.0, 9.0]):
        ingest(temp=temp, seconds_ago=60 - i * 20)  # 60, 40 and 20 seconds ago

    data = client.get(f"/shipments/{shipment['id']}/temperature?minutes=15").json()
    assert data["bucketSeconds"] == 10
    assert len(data["points"]) == 3
    assert min(p["min"] for p in data["points"]) == 4.0
    assert max(p["max"] for p in data["points"]) == 9.0

    assert client.get("/shipments/999/temperature").status_code == 404
    assert client.get(f"/shipments/{shipment['id']}/temperature?minutes=1").status_code == 422


def test_kpis_time_in_range(client, ingest):
    for i, temp in enumerate([5.0, 5.5, 6.0, 9.5]):
        ingest(temp=temp, seconds_ago=40 - i * 10)

    kpis = client.get("/kpis?hours=1").json()
    assert kpis["readings"] == 4
    assert kpis["timeInRangePct"] == 75.0
    assert kpis["excursions"] == 1


def test_retention_deletes_old_readings(client, ingest, monkeypatch):
    import asyncio

    from app.core.config import settings
    from app.services import retention

    monkeypatch.setattr(settings, "retention_hours", 1)
    ingest(temp=5.0, seconds_ago=2 * 3600)
    ingest(temp=5.0)

    readings, _ = asyncio.run(retention.purge())
    assert readings == 1
    assert client.get("/kpis?hours=24").json()["readings"] == 1
