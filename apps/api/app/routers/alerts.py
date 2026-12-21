from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel
from sqlalchemy import func, select

from app.db import Session
from app.deps import Operator, current_user
from app.models import Alert
from app.services import live
from app.services.alert_stats import duration_seconds, summarize

router = APIRouter(prefix="/alerts", tags=["alerts"], dependencies=[Depends(current_user)])

AlertType = Literal["TEMP_EXCURSION", "DOOR_OPEN", "OFF_ROUTE"]
Hours = Annotated[int, Query(ge=1, le=720)]


def serialize(a: Alert, now: datetime) -> dict:
    return {
        "id": a.id,
        "shipment_id": a.shipment_id,
        "type": a.type,
        "severity": a.severity,
        "message": a.message,
        "started_at": a.started_at,
        "resolved_at": a.resolved_at,
        "acknowledged": a.acknowledged,
        "duration_seconds": duration_seconds(a.started_at, a.resolved_at, now),
    }


@router.get("")
async def list_alerts(
    s: Session,
    response: Response,
    status: Literal["open", "resolved", "all"] = "open",
    alert_type: Annotated[AlertType | None, Query(alias="type")] = None,
    shipment_id: int | None = None,
    hours: Hours = 24,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    """Open alerts (any age), or history within the last `hours`. Total in X-Total-Count."""
    now = datetime.now(UTC)
    filters = []
    if status == "open":
        filters.append(Alert.resolved_at.is_(None))
    else:
        filters.append(Alert.started_at >= now - timedelta(hours=hours))
        if status == "resolved":
            filters.append(Alert.resolved_at.is_not(None))
    if alert_type:
        filters.append(Alert.type == alert_type)
    if shipment_id is not None:
        filters.append(Alert.shipment_id == shipment_id)

    total = await s.scalar(select(func.count()).select_from(Alert).where(*filters))
    rows = await s.scalars(
        select(Alert).where(*filters).order_by(Alert.started_at.desc()).limit(limit).offset(offset)
    )
    response.headers["X-Total-Count"] = str(total)
    return [serialize(a, now) for a in rows]


@router.get("/stats")
async def alert_stats(s: Session, hours: Hours = 24):
    """Alerts per type and mean time to resolve over the last `hours`."""
    now = datetime.now(UTC)
    rows = (
        await s.execute(
            select(Alert.type, Alert.started_at, Alert.resolved_at).where(
                Alert.started_at >= now - timedelta(hours=hours)
            )
        )
    ).all()
    return {"hours": hours, **summarize(rows, now)}


class AlertPatch(BaseModel):
    acknowledged: bool


@router.patch("/{alert_id}")
async def patch_alert(alert_id: int, body: AlertPatch, s: Session, _: Operator):
    alert = await s.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(404, "Alert not found")
    alert.acknowledged = body.acknowledged
    await s.commit()

    # Every open dashboard updates, not only the one that clicked
    await live.publish(
        {
            "type": "alert_acknowledged",
            "id": alert.id,
            "shipmentId": alert.shipment_id,
            "acknowledged": alert.acknowledged,
        }
    )
    return serialize(alert, datetime.now(UTC))
