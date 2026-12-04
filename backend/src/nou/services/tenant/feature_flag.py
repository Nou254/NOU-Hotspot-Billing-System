"""Feature flags with a deterministic rollout.

A flag is either on for everyone, on for named tenants, or on for a stable
percentage of tenants. The percentage must not flicker per request, so the bucket
is derived from a hash of the flag key and tenant id.

Specification: Chapter 4 §4.10.
"""

from __future__ import annotations

import hashlib
import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError


async def list_flags(session: AsyncSession) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, key, description, enabled_globally, enabled_tenant_ids, "
                "rollout_percent, created_at, updated_at FROM feature_flags ORDER BY key"
            )
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def get(session: AsyncSession, key: str) -> dict[str, Any] | None:
    row = (
        await session.execute(
            text("SELECT * FROM feature_flags WHERE key = :key"), {"key": key}
        )
    ).mappings().first()
    return dict(row) if row else None


async def upsert(
    session: AsyncSession,
    *,
    key: str,
    description: str | None = None,
    enabled_globally: bool = False,
    enabled_tenant_ids: list[str] | None = None,
    rollout_percent: int = 0,
) -> dict[str, Any]:
    if not 0 <= rollout_percent <= 100:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="Rollout must be 0–100.")
    existing = await get(session, key)
    payload = __import__("json").dumps(enabled_tenant_ids or [])
    if existing:
        await session.execute(
            text(
                "UPDATE feature_flags SET description = :description, "
                "enabled_globally = :globally, enabled_tenant_ids = CAST(:tenants AS jsonb), "
                "rollout_percent = :percent WHERE key = :key"
            ),
            {
                "key": key,
                "description": description,
                "globally": enabled_globally,
                "tenants": payload,
                "percent": rollout_percent,
            },
        )
        return {"key": key, "updated": True}
    await session.execute(
        text(
            "INSERT INTO feature_flags "
            "(id, key, description, enabled_globally, enabled_tenant_ids, rollout_percent, "
            "created_at) VALUES (:id, :key, :description, :globally, CAST(:tenants AS jsonb), "
            ":percent, now())"
        ),
        {
            "id": str(uuid.uuid4()),
            "key": key,
            "description": description,
            "globally": enabled_globally,
            "tenants": payload,
            "percent": rollout_percent,
        },
    )
    return {"key": key, "created": True}


def bucket(key: str, tenant_id: uuid.UUID | str) -> int:
    digest = hashlib.sha256(f"{key}:{tenant_id}".encode()).hexdigest()
    return int(digest[:8], 16) % 100


def evaluate(flag: dict[str, Any], tenant_id: uuid.UUID | str) -> bool:
    if flag.get("enabled_globally"):
        return True
    tenants = flag.get("enabled_tenant_ids") or []
    if isinstance(tenants, str):
        tenants = __import__("json").loads(tenants)
    if str(tenant_id) in {str(item) for item in tenants}:
        return True
    return bucket(str(flag["key"]), tenant_id) < int(flag.get("rollout_percent") or 0)


async def enabled_for(session: AsyncSession, *, tenant_id: uuid.UUID, keys: list[str] | None = None) -> dict[str, bool]:
    flags = await list_flags(session)
    return {
        str(flag["key"]): evaluate(flag, tenant_id)
        for flag in flags
        if keys is None or str(flag["key"]) in keys
    }
