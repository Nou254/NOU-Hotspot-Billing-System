"""Async Redis clients and key namespaces.

Redis is never the source of truth for financial records, tenant data, or the
command queue. It holds the Celery broker/result backend, short-lived session
data, rate-limit counters, the idempotency store, and evictable caches
(system requirements §3.1).

Specification: Chapter 3 §3.9; Chapter 22 §22.7-22.8.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Final

import redis.asyncio as aioredis
from redis.asyncio import Redis

from nou.config import get_settings

# Key namespaces. Every key is namespaced so a shared Redis instance can host
# several environments without collisions.
KEY_PREFIX: Final = "nou"
RATE_LIMIT_PREFIX: Final = f"{KEY_PREFIX}:ratelimit"
IDEMPOTENCY_PREFIX: Final = f"{KEY_PREFIX}:idempotency"
OTP_PREFIX: Final = f"{KEY_PREFIX}:otp"
SESSION_PREFIX: Final = f"{KEY_PREFIX}:session"
CACHE_PREFIX: Final = f"{KEY_PREFIX}:cache"
REVOCATION_PREFIX: Final = f"{KEY_PREFIX}:revoked"

_clients: dict[str, Redis] = {}


def _build(url: str, *, decode: bool = True) -> Redis:
    settings = get_settings()
    return aioredis.from_url(
        url,
        password=settings.redis_password or None,
        encoding="utf-8" if decode else None,
        decode_responses=decode,
        # Docker Desktop's port proxy can take ~2s to accept a connection on
        # Windows, so 2s produced false outages. Keep it well under the request
        # timeout while tolerating that handshake latency.
        socket_connect_timeout=5,
        socket_timeout=5,
        health_check_interval=30,
        retry_on_timeout=True,
    )


def get_redis() -> Redis:
    """Default client: sessions, caches, general purpose."""
    if "default" not in _clients:
        _clients["default"] = _build(get_settings().redis_url)
    return _clients["default"]


def get_rate_limit_redis() -> Redis:
    if "rate_limit" not in _clients:
        _clients["rate_limit"] = _build(get_settings().redis_rate_limit_url)
    return _clients["rate_limit"]


def get_idempotency_redis() -> Redis:
    if "idempotency" not in _clients:
        _clients["idempotency"] = _build(get_settings().redis_idempotency_url)
    return _clients["idempotency"]


def get_cache_redis() -> Redis:
    if "cache" not in _clients:
        _clients["cache"] = _build(get_settings().redis_cache_url)
    return _clients["cache"]


async def get_redis_dependency() -> AsyncIterator[Redis]:
    yield get_redis()


async def check_redis_health() -> bool:
    try:
        return bool(await get_redis().ping())
    except Exception:  # pragma: no cover - health path must never raise
        return False


async def close_redis() -> None:
    for client in _clients.values():
        await client.aclose()
    _clients.clear()


def tenant_key(*parts: str) -> str:
    """Build a colon-separated key, rejecting empty or unsafe segments."""
    cleaned = []
    for part in parts:
        if not part or ":" in part:
            raise ValueError("redis key segments must be non-empty and colon-free")
        cleaned.append(part)
    return ":".join((KEY_PREFIX, *cleaned))
