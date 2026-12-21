from datetime import UTC, datetime, timedelta

from app.services.alert_stats import duration_seconds, summarize

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


def ago(minutes: float) -> datetime:
    return NOW - timedelta(minutes=minutes)


def test_duration_of_a_resolved_alert():
    assert duration_seconds(ago(10), ago(4), NOW) == 360


def test_duration_of_an_open_alert_runs_until_now():
    assert duration_seconds(ago(3), None, NOW) == 180


def test_duration_is_never_negative():
    assert duration_seconds(NOW + timedelta(seconds=5), None, NOW) == 0


def test_summary():
    rows = [
        ("TEMP_EXCURSION", ago(30), ago(20)),  # 10 min
        ("TEMP_EXCURSION", ago(15), ago(13)),  # 2 min
        ("DOOR_OPEN", ago(5), None),  # still open
    ]
    assert summarize(rows, NOW) == {
        "total": 3,
        "open": 1,
        "byType": {"TEMP_EXCURSION": 2, "DOOR_OPEN": 1},
        "meanResolutionSeconds": 360,  # (600 + 120) / 2
    }


def test_summary_without_resolved_alerts():
    assert summarize([("OFF_ROUTE", ago(1), None)], NOW)["meanResolutionSeconds"] is None
    assert summarize([], NOW) == {
        "total": 0,
        "open": 0,
        "byType": {},
        "meanResolutionSeconds": None,
    }
