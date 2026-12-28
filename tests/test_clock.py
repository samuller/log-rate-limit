"""Clock changes must not affect elapsed time for in-memory streams."""

from unittest.mock import patch

from log_rate_limit import StreamRateLimitFilter
from log_rate_limit.streams import StreamsCacheRedis


def test_clock_changes() -> None:
    """Check both forward and backward corrections during the same period."""
    with patch("time.time", return_value=1000) as wall, patch("time.monotonic", return_value=50) as elapsed:
        limiter = StreamRateLimitFilter(period_sec=10)
        assert limiter.trigger("test")
        wall.return_value = 5000
        elapsed.return_value = 59
        assert not limiter.trigger("test")
        wall.return_value = 100
        elapsed.return_value = 60
        assert limiter.trigger("test")
        assert not limiter.should_trigger("test", current_time=1019)
        assert limiter.should_trigger("test", current_time=1020)


def test_expiry_after_clock_changes() -> None:
    """Use the same clock for scheduling checks and expiring streams."""
    with patch("time.time", return_value=1000) as wall, patch("time.monotonic", return_value=50) as elapsed:
        limiter = StreamRateLimitFilter(period_sec=10, expire_check_sec=1)
        limiter.reset_trigger("test")
        wall.return_value = 5000
        limiter._check_expiry(5, "")
        assert limiter._key_size() == 1
        wall.return_value = 100
        elapsed.return_value = 66
        limiter._check_expiry(5, "")
        assert limiter._key_size() == 0


def test_redis_clock() -> None:
    """Redis deadlines must be comparable across hosts."""
    with patch("time.time", return_value=1000), patch("time.monotonic", return_value=50):
        cache = StreamsCacheRedis(redis_url="redis://localhost")
        assert cache.now() == 1000
