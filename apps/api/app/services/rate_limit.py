"""In-memory sliding-window limits for the AI assistant.

One API instance is enough for this project; with several instances this would move to Redis.
"""

import time
from collections import defaultdict, deque

from app.core.config import settings


class SlidingWindow:
    def __init__(self, limit: int, seconds: float) -> None:
        self.limit = limit
        self.seconds = seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def retry_after(self, key: str, now: float) -> float:
        """Seconds until `key` may make another request; 0 if it may now."""
        hits = self._hits[key]
        while hits and hits[0] <= now - self.seconds:
            hits.popleft()
        if len(hits) < self.limit:
            return 0.0
        return hits[0] + self.seconds - now

    def record(self, key: str, now: float) -> None:
        self._hits[key].append(now)

    def reset(self) -> None:
        self._hits.clear()


class AssistantLimits:
    """Per user per minute, plus one daily cap shared by everyone."""

    def __init__(self, per_minute: int, per_day: int) -> None:
        self.user = SlidingWindow(per_minute, 60)
        self.daily = SlidingWindow(per_day, 86_400)

    def check(self, user: str, now: float | None = None) -> float:
        """Record the request if allowed. Returns 0, or the seconds to wait."""
        now = time.monotonic() if now is None else now
        wait = max(self.user.retry_after(user, now), self.daily.retry_after("all", now))
        if wait == 0:
            self.user.record(user, now)
            self.daily.record("all", now)
        return wait

    def reset(self) -> None:
        self.user.reset()
        self.daily.reset()


limits = AssistantLimits(settings.assistant_per_minute, settings.assistant_per_day)
