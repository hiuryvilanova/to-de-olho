"""
Radar Reputacional — Auth rate limiter (Redis + fallback em memória)
"""

import logging
from collections import defaultdict, deque
from threading import Lock
from time import time

from src.core.config import get_settings

logger = logging.getLogger(__name__)


class InMemoryRateLimiter:
    def __init__(self):
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, max_attempts: int, window_seconds: int) -> bool:
        now = time()
        window_start = now - window_seconds
        with self._lock:
            bucket = self._events[key]
            while bucket and bucket[0] < window_start:
                bucket.popleft()
            if len(bucket) >= max_attempts:
                return False
            bucket.append(now)
            return True


class RedisRateLimiter:
    def __init__(self, redis_url: str):
        import redis

        self._redis = redis.from_url(redis_url, decode_responses=True)

    def check(self, key: str, max_attempts: int, window_seconds: int) -> bool:
        try:
            redis_key = f"rl:{key}"
            count = self._redis.incr(redis_key)
            if count == 1:
                self._redis.expire(redis_key, window_seconds)
            return count <= max_attempts
        except Exception as exc:
            logger.warning("Redis rate limit fallback: %s", exc)
            return _memory.check(key, max_attempts, window_seconds)


_memory = InMemoryRateLimiter()
_settings = get_settings()

try:
    auth_rate_limiter: InMemoryRateLimiter | RedisRateLimiter = RedisRateLimiter(_settings.redis_url)
    auth_rate_limiter.check("__ping__", 1, 1)
except Exception:
    auth_rate_limiter = _memory

public_rate_limiter = auth_rate_limiter
