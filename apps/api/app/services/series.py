"""Helpers for time-series queries."""

TARGET_POINTS = 120
MIN_BUCKET_SECONDS = 10


def bucket_seconds(minutes: int) -> int:
    """Bucket size that gives about TARGET_POINTS points for any window.

    15 min -> 10 s, 1 h -> 30 s, 24 h -> 12 min. The chart stays light and readable
    whether it shows the last quarter of an hour or the whole day.
    """
    return max(MIN_BUCKET_SECONDS, round(minutes * 60 / TARGET_POINTS))
