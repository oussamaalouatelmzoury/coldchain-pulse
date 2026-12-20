"""Pure alert rules: no I/O, fully unit-tested."""

from __future__ import annotations

import math
from dataclasses import dataclass

TEMP_EXCURSION = "TEMP_EXCURSION"
DOOR_OPEN = "DOOR_OPEN"
OFF_ROUTE = "OFF_ROUTE"

SEVERITY = {TEMP_EXCURSION: "critical", DOOR_OPEN: "warning", OFF_ROUTE: "warning"}

EARTH_KM = 6371.0


@dataclass(frozen=True)
class Telemetry:
    lat: float
    lng: float
    temp: float
    door_open: bool


@dataclass(frozen=True)
class Limits:
    temp_min: float
    temp_max: float
    route: list[list[float]]
    off_route_km: float = 2.0


def _to_xy(lat: float, lng: float, ref_lat: float) -> tuple[float, float]:
    """Equirectangular projection in km (accurate enough at city/country scale)."""
    x = math.radians(lng) * EARTH_KM * math.cos(math.radians(ref_lat))
    y = math.radians(lat) * EARTH_KM
    return x, y


def distance_to_route_km(lat: float, lng: float, route: list[list[float]]) -> float:
    if not route:
        return 0.0
    if len(route) == 1:
        route = [route[0], route[0]]
    px, py = _to_xy(lat, lng, lat)
    best = math.inf
    for (alat, alng), (blat, blng) in zip(route, route[1:], strict=False):
        ax, ay = _to_xy(alat, alng, lat)
        bx, by = _to_xy(blat, blng, lat)
        dx, dy = bx - ax, by - ay
        seg2 = dx * dx + dy * dy
        t = 0.0 if seg2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg2))
        cx, cy = ax + t * dx, ay + t * dy
        best = min(best, math.hypot(px - cx, py - cy))
    return best


def active_conditions(t: Telemetry, limits: Limits) -> set[str]:
    """Return the alert types that are currently true for this reading."""
    active: set[str] = set()
    if not (limits.temp_min <= t.temp <= limits.temp_max):
        active.add(TEMP_EXCURSION)
    if t.door_open:
        active.add(DOOR_OPEN)
    if distance_to_route_km(t.lat, t.lng, limits.route) > limits.off_route_km:
        active.add(OFF_ROUTE)
    return active


def diff_alerts(open_types: set[str], active: set[str]) -> tuple[set[str], set[str]]:
    """Which alerts to open and which to resolve."""
    return active - open_types, open_types - active


def describe(alert_type: str, t: Telemetry, limits: Limits) -> str:
    if alert_type == TEMP_EXCURSION:
        return f"Temperature {t.temp:.1f} °C outside {limits.temp_min:g}–{limits.temp_max:g} °C"
    if alert_type == DOOR_OPEN:
        return "Container door opened in transit"
    if alert_type == OFF_ROUTE:
        km = distance_to_route_km(t.lat, t.lng, limits.route)
        return f"Vehicle {km:.1f} km away from planned route"
    return alert_type
