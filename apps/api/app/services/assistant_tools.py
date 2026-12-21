"""Read-only tools the assistant can call, with bounded parameters."""

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, select, text

from app.db import AsyncSession
from app.models import Alert, Device, Shipment
from app.routers.kpis import IN_RANGE
from app.routers.shipments import LATEST
from app.services.alert_stats import duration_seconds, summarize
from app.services.assistant import Tool
from app.services.kpis import percentage

ALERT_TYPES = {"TEMP_EXCURSION", "DOOR_OPEN", "OFF_ROUTE"}

# City of every hub and hospital, so "dubai" matches Rashid Hospital
CITY = {
    "Jebel Ali Port": "Dubai",
    "DXB Cargo Village": "Dubai",
    "Dubai CommerCity": "Dubai",
    "KEZAD Abu Dhabi": "Abu Dhabi",
    "Sharjah Airport Free Zone": "Sharjah",
    "Cleveland Clinic Abu Dhabi": "Abu Dhabi",
    "Rashid Hospital": "Dubai",
    "Al Ain Hospital": "Al Ain",
    "Sheikh Khalifa Hospital, Fujairah": "Fujairah",
    "Al Qassimi Hospital, Sharjah": "Sharjah",
    "Saqr Hospital, Ras Al Khaimah": "Ras Al Khaimah",
}


def place_matches(place: str, query: str) -> bool:
    """Case-insensitive match on the place name or its city. An empty query matches all."""
    q = query.strip().lower()
    return not q or q in place.lower() or q in CITY.get(place, "").lower()


TEMPERATURE_SUMMARY = text("""
    SELECT min(r.temp) AS min, max(r.temp) AS max, avg(r.temp) AS avg, count(*) AS total,
           count(*) FILTER (WHERE r.temp NOT BETWEEN s.temp_min AND s.temp_max) AS out_of_range
    FROM readings r
    JOIN shipments s ON s.device_id = r.device_id
    WHERE s.id = :shipment_id AND r.time > now() - make_interval(hours => :hours)
""")


def bounded_int(value: Any, default: int, low: int, high: int) -> int:
    """Model-supplied numbers are untrusted: coerce and clamp them."""
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


SPECS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "list_shipments",
            "description": (
                "List shipments with product, origin, destination (and their cities), safe "
                "temperature range, current temperature, door state and number of open alerts. "
                "Origin and destination filters match the place name or its city, "
                "e.g. 'dubai', 'sharjah', 'abu dhabi', 'rashid'."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "destination": {"type": "string"},
                    "origin": {"type": "string"},
                    "with_open_alerts": {"type": "boolean"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_alerts",
            "description": (
                "Alerts that started in the last N hours (default 24, max 168), newest first, "
                "at most 50. Optional filters: type, status and shipment_id."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "hours": {"type": "integer"},
                    "type": {"type": "string", "enum": sorted(ALERT_TYPES)},
                    "status": {"type": "string", "enum": ["open", "resolved", "all"]},
                    "shipment_id": {"type": "integer"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_temperature_summary",
            "description": (
                "Minimum, maximum and average temperature of one shipment over the last N "
                "hours (default 6, max 168), and the percentage of readings outside its "
                "safe range."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "shipment_id": {"type": "integer"},
                    "hours": {"type": "integer"},
                },
                "required": ["shipment_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_fleet_kpis",
            "description": (
                "Fleet-wide indicators over the last N hours (default 24, max 168): "
                "percentage of readings in range, alert counts and mean time to resolve."
            ),
            "parameters": {"type": "object", "properties": {"hours": {"type": "integer"}}},
        },
    },
]


def make_tools(s: AsyncSession) -> dict[str, Tool]:
    """Bind the tools to a database session for one request."""

    async def list_shipments(args: dict) -> dict:
        destination = str(args.get("destination") or "").lower()
        origin = str(args.get("origin") or "").lower()
        rows = (await s.execute(select(Shipment, Device).join(Device))).all()
        latest = {r.device_id: r for r in (await s.execute(LATEST)).all()}
        open_counts = dict(
            (
                await s.execute(
                    select(Alert.shipment_id, func.count())
                    .where(Alert.resolved_at.is_(None))
                    .group_by(Alert.shipment_id)
                )
            ).all()
        )

        out = []
        for sh, dev in rows:
            if not place_matches(sh.destination, destination):
                continue
            if not place_matches(sh.origin, origin):
                continue
            alerts = open_counts.get(sh.id, 0)
            if args.get("with_open_alerts") is True and alerts == 0:
                continue
            last = latest.get(dev.id)
            out.append(
                {
                    "shipment_id": sh.id,
                    "device": dev.serial,
                    "product": sh.product,
                    "origin": sh.origin,
                    "origin_city": CITY.get(sh.origin),
                    "destination": sh.destination,
                    "destination_city": CITY.get(sh.destination),
                    "safe_range_c": [sh.temp_min, sh.temp_max],
                    "current_temp_c": round(last.temp, 1) if last else None,
                    "door_open": last.door_open if last else None,
                    "open_alerts": alerts,
                }
            )
        return {"count": len(out), "shipments": out}

    async def get_alerts(args: dict) -> dict:
        now = datetime.now(UTC)
        hours = bounded_int(args.get("hours"), 24, 1, 168)
        q = (
            select(Alert, Shipment)
            .join(Shipment, Shipment.id == Alert.shipment_id)
            .where(Alert.started_at >= now - timedelta(hours=hours))
        )
        if args.get("type") in ALERT_TYPES:
            q = q.where(Alert.type == args["type"])
        if args.get("status") == "open":
            q = q.where(Alert.resolved_at.is_(None))
        elif args.get("status") == "resolved":
            q = q.where(Alert.resolved_at.is_not(None))
        if args.get("shipment_id") is not None:
            q = q.where(Alert.shipment_id == bounded_int(args["shipment_id"], 0, 0, 10**9))

        rows = (await s.execute(q.order_by(Alert.started_at.desc()).limit(50))).all()
        return {
            "hours": hours,
            "returned": len(rows),
            "alerts": [
                {
                    "alert_id": a.id,
                    "shipment_id": sh.id,
                    "product": sh.product,
                    "destination": sh.destination,
                    "type": a.type,
                    "severity": a.severity,
                    "message": a.message,
                    "started_at": a.started_at,
                    "resolved_at": a.resolved_at,
                    "duration_minutes": round(
                        duration_seconds(a.started_at, a.resolved_at, now) / 60, 1
                    ),
                }
                for a, sh in rows
            ],
        }

    async def get_temperature_summary(args: dict) -> dict:
        shipment_id = bounded_int(args.get("shipment_id"), 0, 0, 10**9)
        hours = bounded_int(args.get("hours"), 6, 1, 168)
        sh = await s.get(Shipment, shipment_id)
        if sh is None:
            return {"error": f"Shipment {shipment_id} not found"}
        r = (
            await s.execute(TEMPERATURE_SUMMARY, {"shipment_id": shipment_id, "hours": hours})
        ).one()
        return {
            "shipment_id": shipment_id,
            "product": sh.product,
            "hours": hours,
            "safe_range_c": [sh.temp_min, sh.temp_max],
            "readings": r.total,
            "min_c": r.min,
            "max_c": r.max,
            "avg_c": round(r.avg, 2) if r.avg is not None else None,
            "pct_out_of_range": percentage(r.out_of_range, r.total),
        }

    async def get_fleet_kpis(args: dict) -> dict:
        now = datetime.now(UTC)
        hours = bounded_int(args.get("hours"), 24, 1, 168)
        readings = (await s.execute(IN_RANGE, {"hours": hours})).one()
        alerts = (
            await s.execute(
                select(Alert.type, Alert.started_at, Alert.resolved_at).where(
                    Alert.started_at >= now - timedelta(hours=hours)
                )
            )
        ).all()
        stats = summarize(alerts, now)
        return {
            "hours": hours,
            "time_in_range_pct": percentage(readings.in_range, readings.total),
            "alerts": stats["total"],
            "open_alerts": stats["open"],
            "alerts_by_type": stats["byType"],
            "mean_resolution_seconds": stats["meanResolutionSeconds"],
        }

    return {
        "list_shipments": list_shipments,
        "get_alerts": get_alerts,
        "get_temperature_summary": get_temperature_summary,
        "get_fleet_kpis": get_fleet_kpis,
    }
