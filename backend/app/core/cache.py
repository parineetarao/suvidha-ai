"""
core/cache.py

Small Redis-backed response cache for sync endpoints. Fails open: if Redis
is unreachable the caller just computes the value as if there were no cache.
"""

import hashlib
import json
import logging

from redis import Redis
from redis.exceptions import RedisError

from app.config import settings

logger = logging.getLogger(__name__)

_client: Redis | None = None


def _redis() -> Redis:
    global _client
    if _client is None:
        _client = Redis.from_url(settings.redis_url, socket_timeout=2, socket_connect_timeout=2)
    return _client


def make_key(namespace: str, payload: dict) -> str:
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return f"cache:{namespace}:{digest}"


def get_bytes(key: str) -> bytes | None:
    try:
        return _redis().get(key)
    except RedisError:
        logger.warning("cache get failed for %s", key, exc_info=True)
        return None


def set_bytes(key: str, value: bytes, ttl_seconds: int) -> None:
    try:
        _redis().set(key, value, ex=ttl_seconds)
    except RedisError:
        logger.warning("cache set failed for %s", key, exc_info=True)
