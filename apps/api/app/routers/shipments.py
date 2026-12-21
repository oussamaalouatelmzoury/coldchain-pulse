from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select, text

from app.db import Session
from app.deps import current_user
from app.models import Alert, Device, Reading, Shipment
from app.services.series import bucket_seconds

router = APIRouter(prefix="/shipments", tags=["shipments"], dependencies=[Depends(current_user)])

LATEST = text("""
    SELECT DISTINCT ON (device_id) device_id, time, lat, lng, temp, door_open
    FROM readings
    WHERE time > now() - interval '15 minutes'
    ORDER BY device_id, time DESC
""")

# TimescaleDB downsampling: one row per bucket instead of every raw reading
TEMPERATURE = text("""
    SELECT time_bucket(make_interval(secs => :bucket), time) AS bucket,
           avg(temp)       AS avg,
           min(temp)       AS min,
           max(temp)       AS max,
           bool_or(door_open) AS door_open
    FROM readings
    WHERE device_id = :device_id
      AND time > now() - make_interval(mins => :minutes)
    GROUP BY bucket
    ORDER BY bucket
""")


@router.get("")
async def list_shipments(s: Session):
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
        last = latest.get(dev.id)
        out.append(
            {
                "id": sh.id,
                "deviceSerial": dev.serial,
                "product": sh.product,
                "origin": sh.origin,
                "destination": sh.destination,
                "route": sh.route,
                "tempMin": sh.temp_min,
                "tempMax": sh.temp_max,
                "status": sh.status,
                "openAlerts": open_counts.get(sh.id, 0),
                "last": None
                if last is None
                else {
                    "time": last.time,
                    "lat": last.lat,
                    "lng": last.lng,
                    "temp": last.temp,
                    "doorOpen": last.door_open,
                },
            }
        )
    return out


@router.get("/{shipment_id}")
async def get_shipment(shipment_id: int, s: Session):
    sh = await s.get(Shipment, shipment_id)
    if sh is None:
        raise HTTPException(404, "Shipment not found")
    return sh


@router.get("/{shipment_id}/readings")
async def get_readings(shipment_id: int, s: Session, minutes: int = 60):
    sh = await s.get(Shipment, shipment_id)
    if sh is None:
        raise HTTPException(404, "Shipment not found")
    since = datetime.now(UTC) - timedelta(minutes=minutes)
    rows = await s.scalars(
        select(Reading)
        .where(Reading.device_id == sh.device_id, Reading.time >= since)
        .order_by(Reading.time)
    )
    return rows.all()


@router.get("/{shipment_id}/temperature")
async def get_temperature(
    shipment_id: int,
    s: Session,
    minutes: Annotated[int, Query(ge=5, le=1440)] = 60,
):
    """Temperature downsampled with time_bucket: about 120 points for any window."""
    sh = await s.get(Shipment, shipment_id)
    if sh is None:
        raise HTTPException(404, "Shipment not found")

    bucket = bucket_seconds(minutes)
    rows = (
        await s.execute(
            TEMPERATURE, {"device_id": sh.device_id, "minutes": minutes, "bucket": bucket}
        )
    ).all()
    return {
        "tempMin": sh.temp_min,
        "tempMax": sh.temp_max,
        "bucketSeconds": bucket,
        "points": [
            {
                "time": r.bucket,
                "avg": round(r.avg, 2),
                "min": r.min,
                "max": r.max,
                "doorOpen": r.door_open,
            }
            for r in rows
        ],
    }
