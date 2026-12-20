from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.db import Session
from app.models import Alert

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("")
async def list_alerts(
    s: Session,
    status: Literal["open", "resolved", "all"] = "open",
    limit: int = 100,
):
    q = select(Alert).order_by(Alert.started_at.desc()).limit(limit)
    if status == "open":
        q = q.where(Alert.resolved_at.is_(None))
    elif status == "resolved":
        q = q.where(Alert.resolved_at.is_not(None))
    return (await s.scalars(q)).all()


class AlertPatch(BaseModel):
    acknowledged: bool


@router.patch("/{alert_id}")
async def patch_alert(alert_id: int, body: AlertPatch, s: Session):
    alert = await s.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(404, "Alert not found")
    alert.acknowledged = body.acknowledged
    await s.commit()
    return alert
