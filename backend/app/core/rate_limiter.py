"""
Distributed Sliding-Window Rate Limiter for TenderForge.

Uses Redis Sorted Sets (via an atomic Lua script) when REDIS_URL is configured
so all Uvicorn worker processes share a single rate-limit window. Falls back to
an in-memory sliding-window store when REDIS_URL is unset (local dev/testing)
or if Redis is temporarily unreachable.
"""

from __future__ import annotations

import threading
import time
import uuid
from collections import defaultdict
from typing import Any, Dict, List, Optional

import redis

from backend.app.core.config import settings
from backend.app.core.exceptions import RateLimitException
from backend.app.core.logging import get_logger

logger = get_logger("tenderforge.rate_limiter")

# Atomic sliding-window check-and-increment Lua script.
# KEYS[1] = rate limit key
# ARGV[1] = now_ms (int)
# ARGV[2] = window_ms (int)
# ARGV[3] = limit (int)
# ARGV[4] = unique member id (str)
# Returns: {allowed (0 or 1), current_count}
_SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now_ms = tonumber(ARGV[1])
local window_ms = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local member = ARGV[4]

local cutoff = now_ms - window_ms
redis.call('ZREMRANGEBYSCORE', key, '-inf', cutoff)

local count = redis.call('ZCARD', key)
if count >= limit then
    return {0, count}
end

redis.call('ZADD', key, now_ms, member)
redis.call('PEXPIRE', key, window_ms)
return {1, count + 1}
"""


class RateLimiter:
    """Sliding-window rate limiter backed by Redis with in-memory fallback."""

    def __init__(self, redis_client: Optional[Any] = None) -> None:
        self._lock = threading.Lock()
        self._redis_client: Optional[Any] = redis_client
        self._redis_initialized = redis_client is not None
        self._memory_attempts: Dict[str, List[float]] = defaultdict(list)

    def _get_redis_client(self) -> Optional[Any]:
        """Lazily initialize the Redis client when REDIS_URL is configured."""
        if self._redis_initialized:
            return self._redis_client

        with self._lock:
            if self._redis_initialized:
                return self._redis_client
            redis_url = (settings.REDIS_URL or "").strip()
            if redis_url:
                try:
                    self._redis_client = redis.Redis.from_url(
                        redis_url,
                        decode_responses=True,
                        socket_connect_timeout=2,
                        socket_timeout=2,
                    )
                except Exception as exc:
                    logger.error(f"Failed to initialize Redis client: {exc}")
                    self._redis_client = None
            else:
                self._redis_client = None
            self._redis_initialized = True
            return self._redis_client

    def reset_client(self, redis_client: Optional[Any] = None) -> None:
        """Reset or inject a Redis client (primarily for testing)."""
        with self._lock:
            self._redis_client = redis_client
            self._redis_initialized = redis_client is not None
            self._memory_attempts.clear()

    def _check_memory(self, key: str, limit: int, window_seconds: int) -> None:
        """Per-process sliding-window fallback when Redis is unavailable."""
        now = time.time()
        cutoff = now - window_seconds
        with self._lock:
            attempts = [t for t in self._memory_attempts[key] if t > cutoff]
            self._memory_attempts[key] = attempts
            if len(attempts) >= limit:
                logger.warning(
                    f"Rate limit exceeded (memory) for key '{key}': "
                    f"{len(attempts)} attempts in {window_seconds}s"
                )
                raise RateLimitException(
                    f"Too many login attempts. Please try again in {window_seconds} seconds."
                )
            self._memory_attempts[key].append(now)

    def check_and_record(
        self,
        key: str,
        limit: int,
        window_seconds: int = 60,
        log_context: Optional[str] = None,
    ) -> None:
        """Check sliding window for `key` and record the attempt if under `limit`.

        Raises:
            RateLimitException: If `limit` attempts have already occurred within `window_seconds`.
        """
        client = self._get_redis_client()
        if client is not None:
            now_ms = int(time.time() * 1000)
            window_ms = window_seconds * 1000
            member = f"{now_ms}:{uuid.uuid4().hex}"
            try:
                result = client.eval(
                    _SLIDING_WINDOW_LUA,
                    1,
                    key,
                    now_ms,
                    window_ms,
                    limit,
                    member,
                )
                allowed = int(result[0])
                count = int(result[1])
                if not allowed:
                    ctx = log_context or key
                    logger.warning(
                        f"Rate limit exceeded (redis) for {ctx}: "
                        f"{count} attempts in {window_seconds}s"
                    )
                    raise RateLimitException(
                        f"Too many login attempts. Please try again in {window_seconds} seconds."
                    )
                return
            except RateLimitException:
                raise
            except Exception as exc:
                logger.error(
                    f"Redis rate limiter error ({exc}); falling back to in-memory limiter."
                )

        self._check_memory(key, limit, window_seconds)


# Shared module-level instance used by AuthService across workers
login_rate_limiter = RateLimiter()
