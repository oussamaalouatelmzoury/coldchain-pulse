import pytest

from app.services.kpis import percentage


def test_no_data_gives_none():
    assert percentage(0, 0) is None


@pytest.mark.parametrize(
    ("part", "total", "expected"),
    [(45, 50, 90.0), (2, 3, 66.7), (50, 50, 100.0), (0, 10, 0.0)],
)
def test_percentage(part, total, expected):
    assert percentage(part, total) == expected
