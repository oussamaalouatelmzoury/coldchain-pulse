import pytest

from app.services.series import MIN_BUCKET_SECONDS, TARGET_POINTS, bucket_seconds


@pytest.mark.parametrize(
    ("minutes", "expected"),
    [(5, MIN_BUCKET_SECONDS), (15, MIN_BUCKET_SECONDS), (60, 30), (360, 180), (1440, 720)],
)
def test_bucket_size(minutes, expected):
    assert bucket_seconds(minutes) == expected


@pytest.mark.parametrize("minutes", [5, 15, 60, 360, 1440])
def test_never_more_than_target_points(minutes):
    assert minutes * 60 / bucket_seconds(minutes) <= TARGET_POINTS
