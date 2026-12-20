from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select, text

from app.db import AsyncSession, get_session
from app.models import Alert, Device, Reading, Shipment

router = APIRouter(prefix="/shipments", tags=["shipments"])

LATEST = text("""
    SELECT DISTINCT ON (device_id) device_id, time, lat, lng, temp, door_open
    FROM readings
    WHERE time > now() - interval '15 minutes'
    ORDER BY device_id, time DESC
""")


@router.get("")
async def list_shipments(s: AsyncSession = Depends(get_session)):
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
async def get_shipment(shipment_id: int, s: AsyncSession = Depends(get_session)):
    sh = await s.get(Shipment, shipment_id)
    if sh is None:
        raise HTTPException(404, "Shipment not found")
    return sh


@router.get("/{shipment_id}/readings")
async def get_readings(shipment_id: int, minutes: int = 60, s: AsyncSession = Depends(get_session)):
    sh = await s.get(Shipment, shipment_id)
    if sh is None:
        raise HTTPException(404, "Shipment not found")
    since = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    rows = await s.scalars(
        select(Reading)
        .where(Reading.device_id == sh.device_id, Reading.time >= since)
        .order_by(Reading.time)
    )
    return rows.all()
