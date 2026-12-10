import json
import time
from typing import Any, Optional

from app.core.config import get_settings
from app.core.logging import logger


class CacheService:
    """Thread-safe in-memory cache with optional Redis backing."""

    def __init__(self) -> None:
        self._memory: dict[str, tuple[float, Any]] = {}
        self._redis = None
        settings = get_settings()
        if settings.REDIS_URL:
            try:
                import redis

                client = redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=0.5)
                client.ping()
                self._redis = client
            except Exception:
                self._redis = None

    def get(self, key: str, default: Any = None) -> Any:
        if self._redis is not None:
            try:
                raw = self._redis.get(key)
                if raw is not None:
                    return json.loads(raw)
                return default
            except Exception as exc:
                logger.debug("Redis get fallback to memory for %s: %s", key, exc)

        entry = self._memory.get(key)
        if not entry:
            return default
        expires_at, val = entry
        if expires_at and time.time() > expires_at:
            self._memory.pop(key, None)
            return default
        return val

    def set(self, key: str, value: Any, ttl_seconds: int = 3600) -> None:
        if self._redis is not None:
            try:
                self._redis.setex(key, ttl_seconds, json.dumps(value, default=str))
                return
            except Exception as exc:
                logger.debug("Redis set fallback to memory for %s: %s", key, exc)

        expires_at = time.time() + ttl_seconds if ttl_seconds > 0 else 0
        self._memory[key] = (expires_at, value)

    def delete(self, key: str) -> None:
        if self._redis is not None:
            try:
                self._redis.delete(key)
            except Exception:
                pass
        self._memory.pop(key, None)


cache = CacheService()

