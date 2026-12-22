from app.services.rate_limit import AssistantLimits


def test_per_user_limit_and_sliding_window():
    limits = AssistantLimits(per_minute=2, per_day=100)
    assert limits.check("a", now=0) == 0
    assert limits.check("a", now=1) == 0
    assert limits.check("a", now=2) == 58
    assert limits.check("b", now=2) == 0  # other users are not affected
    assert limits.check("a", now=60) == 0  # the first request left the window


def test_daily_cap_is_shared_by_everyone():
    limits = AssistantLimits(per_minute=10, per_day=3)
    for user in ("a", "b", "c"):
        assert limits.check(user, now=0) == 0
    assert limits.check("d", now=10) == 86_390


def test_rejected_requests_do_not_count():
    limits = AssistantLimits(per_minute=1, per_day=100)
    limits.check("a", now=0)
    for t in range(1, 60):
        assert limits.check("a", now=t) > 0
    assert limits.check("a", now=60) == 0
