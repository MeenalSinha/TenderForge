"""
Unit Tests: Distributed Redis-backed Sliding-Window Rate Limiter.
"""

from __future__ import annotations

import time
from typing import Dict, List, Tuple

import pytest

from backend.app.core.config import settings
from backend.app.core.exceptions import RateLimitException
from backend.app.core.rate_limiter import RateLimiter, login_rate_limiter
from backend.app.services.auth_service import check_login_rate_limit


class FakeRedisBackend:
    """In-memory simulation of Redis ZSET + Lua sliding-window semantics.

    Shared across multiple RateLimiter instances to simulate multiple Uvicorn
    workers talking to a single Redis instance.
    """

    def __init__(self) -> None:
        self._zsets: Dict[str, List[Tuple[float, str]]] = {}

    def eval(self, script: str, numkeys: int, *args) -> List[int]:
        assert numkeys == 1
        key = str(args[0])
        now_ms = int(args[1])
        window_ms = int(args[2])
        limit = int(args[3])
        member = str(args[4])

        cutoff = now_ms - window_ms
        entries = self._zsets.get(key, [])
        entries = [(score, m) for score, m in entries if score > cutoff]
        self._zsets[key] = entries

        if len(entries) >= limit:
            return [0, len(entries)]

        entries.append((float(now_ms), member))
        return [1, len(entries)]


class FailingRedisClient:
    """Simulates a Redis outage to verify graceful fallback."""

    def eval(self, *args, **kwargs):
        raise ConnectionError("Redis connection refused")


def test_multi_worker_shared_redis_window():
    """Two worker RateLimiter instances sharing Redis enforce a single combined limit."""
    shared_redis = FakeRedisBackend()
    worker_1 = RateLimiter(redis_client=shared_redis)
    worker_2 = RateLimiter(redis_client=shared_redis)

    key = "ratelimit:login:victim@example.com:1.2.3.4"
    limit = 4

    # Interleave requests across two workers: 4 total allowed
    worker_1.check_and_record(key, limit=limit, window_seconds=60)
    worker_2.check_and_record(key, limit=limit, window_seconds=60)
    worker_1.check_and_record(key, limit=limit, window_seconds=60)
    worker_2.check_and_record(key, limit=limit, window_seconds=60)

    # 5th attempt on either worker must be blocked (no 2x/4x multiplier)
    with pytest.raises(RateLimitException):
        worker_1.check_and_record(key, limit=limit, window_seconds=60)
    with pytest.raises(RateLimitException):
        worker_2.check_and_record(key, limit=limit, window_seconds=60)


def test_redis_fallback_to_memory_on_error():
    """If Redis raises an error, RateLimiter falls back to per-process memory."""
    limiter = RateLimiter(redis_client=FailingRedisClient())
    key = "ratelimit:login:fallback@example.com:127.0.0.1"

    limiter.check_and_record(key, limit=2, window_seconds=60)
    limiter.check_and_record(key, limit=2, window_seconds=60)
    with pytest.raises(RateLimitException):
        limiter.check_and_record(key, limit=2, window_seconds=60)


def test_memory_window_expires():
    """Attempts older than window_seconds are evicted."""
    limiter = RateLimiter(redis_client=None)
    limiter._redis_initialized = True
    key = "ratelimit:login:expire@example.com:127.0.0.1"

    limiter.check_and_record(key, limit=1, window_seconds=1)
    with pytest.raises(RateLimitException):
        limiter.check_and_record(key, limit=1, window_seconds=1)

    time.sleep(1.05)
    limiter.check_and_record(key, limit=1, window_seconds=1)


def test_check_login_rate_limit_uses_shared_limiter(monkeypatch):
    """check_login_rate_limit delegates to login_rate_limiter."""
    shared_redis = FakeRedisBackend()
    login_rate_limiter.reset_client(shared_redis)
    monkeypatch.setattr(settings, "AUTH_RATE_LIMIT_PER_MINUTE", 2)

    try:
        check_login_rate_limit("User@Example.com", "10.0.0.5")
        check_login_rate_limit("user@example.com", "10.0.0.5")
        with pytest.raises(RateLimitException):
            check_login_rate_limit("user@example.com", "10.0.0.5")
    finally:
        login_rate_limiter.reset_client(None)
