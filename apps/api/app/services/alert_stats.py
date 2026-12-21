"""Pure helpers for alert durations and statistics: no I/O, unit-tested."""

from collections import Counter
from collections.abc import Iterable
from datetime import datetime


def duration_seconds(started_at: datetime, resolved_at: datetime | None, now: datetime) -> int:
    """How long an alert lasted, or has lasted so far if it is still open."""
    end = resolved_at or now
    return max(0, int((end - started_at).total_seconds()))


def summarize(rows: Iterable[tuple[str, datetime, datetime | None]], now: datetime) -> dict:
    """Counts per type and mean time to resolve for (type, started_at, resolved_at) rows."""
    rows = list(rows)
    resolved = [duration_seconds(start, end, now) for _, start, end in rows if end is not None]
    return {
        "total": len(rows),
        "open": sum(1 for _, _, end in rows if end is None),
        "byType": dict(Counter(kind for kind, _, _ in rows)),
        "meanResolutionSeconds": round(sum(resolved) / len(resolved)) if resolved else None,
    }
