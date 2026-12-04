"""Expiring commands the agent never picked up.

A command that reaches its deadline is useless: applying it later could suspend a
subscriber who has since paid. Expiry is therefore a state change, not a delete.

Specification: Chapter 12 §12.6.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError


async def scan(session: AsyncSession) -> int:
    result = await session.execute(
        text(
            "UPDATE provisioning_commands SET status = 'expired', "
            "last_error = COALESCE(last_error, 'deadline passed'), updated_at = now() "
            "WHERE status IN ('queued','dispatched') AND expires_at <= now()"
        )
    )
    return int(result.rowcount or 0)


async def counts(session: AsyncSession) -> dict[str, int]:
    rows = (
        await session.execute(
            text("SELECT status, COUNT(*) AS total FROM provisioning_commands GROUP BY status")
        )
    ).mappings().all()
    return {str(row["status"]): int(row["total"]) for row in rows}


async def aged(session: AsyncSession, *, minutes: int = 60, limit: int = 50) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, router_id, command_type, status, attempts, created_at "
                "FROM provisioning_commands WHERE status IN ('queued','dispatched') "
                "AND created_at < now() - make_interval(mins => :minutes) "
                "ORDER BY created_at LIMIT :limit"
            ),
            {"minutes": minutes, "limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def expire_one(session: AsyncSession, command_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "UPDATE provisioning_commands SET status = 'expired', updated_at = now() "
                "WHERE id = :id AND status IN ('queued','dispatched') RETURNING id"
            ),
            {"id": str(command_id)},
        )
    ).scalar_one_or_none()
    if row is None:
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Command is already closed.")
    return {"id": str(command_id), "status": "expired"}
