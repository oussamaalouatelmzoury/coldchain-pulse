from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, text

from app.db import Session
from app.deps import current_user
from app.models import Alert
from app.services.alert_stats import summarize
from app.services.kpis import percentage

router = APIRouter(prefix="/kpis", tags=["kpis"], dependencies=[Depends(current_user)])

# Readings arrive at a fixed interval, so the share of readings in range
# is a good approximation of the share of time in range
IN_RANGE = text("""
    SELECT count(*) FILTER (WHERE r.temp BETWEEN s.temp_min AND s.temp_max) AS in_range,
           count(*) AS total
    FROM readings r
    JOIN shipments s ON s.device_id = r.device_id
    WHERE r.time > now() - make_interval(hours => :hours)
""")


@router.get("")
async def get_kpis(s: Session, hours: Annotated[int, Query(ge=1, le=720)] = 24):
    """Fleet-wide indicators over the last `hours`."""
    now = datetime.now(UTC)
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
        "timeInRangePct": percentage(readings.in_range, readings.total),
        "readings": readings.total,
        "alerts": stats["total"],
        "excursions": stats["byType"].get("TEMP_EXCURSION", 0),
        "meanResolutionSeconds": stats["meanResolutionSeconds"],
    }
