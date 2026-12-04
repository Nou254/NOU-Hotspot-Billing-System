"""Structural idempotency.

Three guarantees, all enforced rather than best-effort:

- **Payment callback**: unique on ``(tenant_id, provider, provider_txn_id)``
  in the database, with this Redis store as the fast duplicate guard.
- **Payment initiation**: ``hash(tenant, subscriber, package_version, phone,
  floor_to_60s(now))`` — a double tap returns the existing transaction.
- **Provisioning command**: ``command_id`` is the key the router agent uses to
  refuse a duplicate execution.

The Redis store is an optimisation and a concurrency lock; the database
constraint is the guarantee (Chapter 9 §9.7.4, Chapter 13 §13.5).

Specification: Chapter 22 §22.8, Chapter 3 §3.9.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final

from redis.asyncio import Redis

from nou.core.redis import IDEMPOTENCY_PREFIX

DEFAULT_TTL_SECONDS: Final = 86_400  # 24 hours (Chapter 22 §22.8.4)
INITIATION_WINDOW_SECONDS: Final = 60


@dataclass(frozen=True, slots=True)
class StoredResponse:
    status_code: int
    body: dict[str, Any]
    headers: dict[str, str]

    def to_json(self) -> str:
        return json.dumps(
            {
                "status_code": self.status_code,
                "body": self.body,
                "headers": self.headers,
            },
            separators=(",", ":"),
            sort_keys=True,
        )

    @classmethod
    def from_json(cls, raw: str) -> StoredResponse:
        data = json.loads(raw)
        return cls(
            status_code=int(data["status_code"]),
            body=dict(data["body"]),
            headers={str(k): str(v) for k, v in data.get("headers", {}).items()},
        )


class IdempotencyStore:
    """Redis-backed replay store, scoped to tenant and key."""

    def __init__(self, redis: Redis, *, ttl_seconds: int = DEFAULT_TTL_SECONDS) -> None:
        self._redis = redis
        self._ttl = ttl_seconds

    @staticmethod
    def _key(tenant_id: str, idempotency_key: str) -> str:
        # The tenant is part of the key so two tenants may use the same value.
        digest = hashlib.sha256(
            f"{tenant_id}:{idempotency_key}".encode()
        ).hexdigest()
        return f"{IDEMPOTENCY_PREFIX}:{digest}"

    async def get(self, tenant_id: str, idempotency_key: str) -> StoredResponse | None:
        raw = await self._redis.get(self._key(tenant_id, idempotency_key))
        if raw is None:
            return None
        value = raw.decode() if isinstance(raw, bytes) else str(raw)
        try:
            return StoredResponse.from_json(value)
        except (json.JSONDecodeError, KeyError):
            return None

    async def store(
        self,
        tenant_id: str,
        idempotency_key: str,
        response: StoredResponse,
    ) -> None:
        await self._redis.set(
            self._key(tenant_id, idempotency_key),
            response.to_json(),
            ex=self._ttl,
        )

    async def acquire(
        self, tenant_id: str, idempotency_key: str, *, ttl_seconds: int = 30
    ) -> bool:
        """Best-effort in-flight lock so two identical requests do not race."""
        acquired = await self._redis.set(
            f"{self._key(tenant_id, idempotency_key)}:lock",
            "1",
            nx=True,
            ex=ttl_seconds,
        )
        return bool(acquired)

    async def release(self, tenant_id: str, idempotency_key: str) -> None:
        await self._redis.delete(f"{self._key(tenant_id, idempotency_key)}:lock")


def floor_to_window(now: datetime | None = None, *, window_seconds: int = INITIATION_WINDOW_SECONDS) -> int:
    moment = now or datetime.now(UTC)
    return int(moment.timestamp()) // window_seconds * window_seconds


def initiation_key(
    *,
    tenant_id: str,
    subscriber_id: str,
    package_version_id: str,
    phone: str,
    now: datetime | None = None,
    window_seconds: int = INITIATION_WINDOW_SECONDS,
) -> str:
    """The server-side idempotency key for payment initiation.

    A second tap inside the same 60-second window returns the existing
    transaction instead of creating a second one.
    """
    normalised_phone = "".join(ch for ch in phone if ch.isdigit())
    raw = "|".join(
        (
            tenant_id,
            subscriber_id,
            package_version_id,
            normalised_phone,
            str(floor_to_window(now, window_seconds=window_seconds)),
        )
    )
    return hashlib.sha256(raw.encode()).hexdigest()


def callback_key(*, tenant_id: str, provider: str, provider_txn_id: str) -> str:
    """The duplicate guard for provider callbacks (the DB constraint owns it)."""
    raw = f"{tenant_id}|{provider}|{provider_txn_id}"
    return hashlib.sha256(raw.encode()).hexdigest()


def provisioning_key(*, tenant_id: str, subscription_id: str, command_type: str) -> str:
    """The agent's duplicate-execution key; stable across retries."""
    raw = f"{tenant_id}|{subscription_id}|{command_type}"
    return hashlib.sha256(raw.encode()).hexdigest()


def now_epoch_seconds() -> int:
    return int(time.time())
