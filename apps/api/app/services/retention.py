"""Deletes old telemetry so the free database tier never fills up."""

import asyncio
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete

from app.core.config import settings
from app.db import SessionLocal
from app.models import Alert, Reading

log = logging.getLogger("retention")


async def purge(now: datetime | None = None) -> tuple[int, int]:
    cutoff = (now or datetime.now(UTC)) - timedelta(hours=settings.retention_hours)
    async with SessionLocal() as s:
        readings = await s.execute(delete(Reading).where(Reading.time < cutoff))
        alerts = await s.execute(delete(Alert).where(Alert.resolved_at < cutoff))
        await s.commit()
    return readings.rowcount, alerts.rowcount


async def run() -> None:
    if settings.retention_hours <= 0:
        return
    while True:
        try:
            readings, alerts = await purge()
            log.info("Retention: deleted %d readings and %d resolved alerts", readings, alerts)
        except Exception:
            log.exception("Retention run failed")
        await asyncio.sleep(3600)
