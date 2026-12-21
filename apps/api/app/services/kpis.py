"""Pure KPI helpers: no I/O, unit-tested."""


def percentage(part: int, total: int) -> float | None:
    """Share of `part` in `total` as a percentage with one decimal; None when there is no data."""
    if total <= 0:
        return None
    return round(100 * part / total, 1)
