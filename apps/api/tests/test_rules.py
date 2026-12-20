from app.services import rules
from app.services.rules import Limits, Telemetry

ROUTE = [[25.011, 55.061], [24.4996, 54.3895]]  # Jebel Ali -> Abu Dhabi
LIMITS = Limits(temp_min=2.0, temp_max=8.0, route=ROUTE, off_route_km=2.0)


def t(temp=5.0, door=False, lat=25.011, lng=55.061):
    return Telemetry(lat=lat, lng=lng, temp=temp, door_open=door)


def test_normal_reading_has_no_alerts():
    assert rules.active_conditions(t(), LIMITS) == set()


def test_temperature_boundaries_are_inclusive():
    assert rules.active_conditions(t(temp=2.0), LIMITS) == set()
    assert rules.active_conditions(t(temp=8.0), LIMITS) == set()


def test_temperature_excursion():
    assert rules.TEMP_EXCURSION in rules.active_conditions(t(temp=9.3), LIMITS)
    assert rules.TEMP_EXCURSION in rules.active_conditions(t(temp=1.2), LIMITS)


def test_door_open():
    assert rules.active_conditions(t(door=True), LIMITS) == {rules.DOOR_OPEN}


def test_point_on_route_midpoint_is_close():
    mid = ((ROUTE[0][0] + ROUTE[1][0]) / 2, (ROUTE[0][1] + ROUTE[1][1]) / 2)
    assert rules.distance_to_route_km(*mid, ROUTE) < 0.5


def test_off_route():
    # Al Ain is ~100 km away from the coastal road
    assert rules.OFF_ROUTE in rules.active_conditions(t(lat=24.2167, lng=55.744), LIMITS)


def test_diff_opens_and_resolves():
    to_open, to_resolve = rules.diff_alerts({"DOOR_OPEN"}, {"TEMP_EXCURSION"})
    assert to_open == {"TEMP_EXCURSION"}
    assert to_resolve == {"DOOR_OPEN"}


def test_describe_temperature():
    msg = rules.describe(rules.TEMP_EXCURSION, t(temp=9.34), LIMITS)
    assert "9.3" in msg and "2–8" in msg
