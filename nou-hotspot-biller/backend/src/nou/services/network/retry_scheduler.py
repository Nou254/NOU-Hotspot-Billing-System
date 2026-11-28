"""Retrying commands that were dispatched but never acknowledged.

Backoff comes from ``command_policies`` so a tenant can slow down retries against
flaky links without a deploy. Exhausted commands are marked failed, not retried
forever.

Specification: Chapter 12 §12.6.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

DEFAULT_BACKOFF_SECONDS = 30


async def policy_for(session: AsyncSession, command_type: str) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT command_type, max_attempts, ttl_seconds, backoff_seconds "
                "FROM command_policies WHERE command_type = :type"
            ),
            {"type": command_type},
        )
    ).mappings().first()
    if row is None:
        return {
            "command_type": command_type,
            "max_attempts": 5,
            "ttl_seconds": 300,
            "backoff_seconds": DEFAULT_BACKOFF_SECONDS,
        }
    return dict(row)


async def due(session: AsyncSession, *, limit: int = 25) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT c.id, c.command_type, c.attempts, c.max_attempts, c.dispatched_at, "
                "COALESCE(p.backoff_seconds, :default) AS backoff_seconds "
                "FROM provisioning_commands c "
                "LEFT JOIN command_policies p ON p.command_type = c.command_type "
                "WHERE c.status = 'dispatched' AND c.expires_at > now() "
                "AND c.attempts < c.max_attempts "
                "AND (c.dispatched_at IS NULL OR c.dispatched_at < now() - make_interval(secs => "
                "    COALESCE(p.backoff_seconds, :default) * c.attempts)) "
                "ORDER BY c.dispatched_at NULLS FIRST LIMIT :limit"
            ),
            {"default": DEFAULT_BACKOFF_SECONDS, "limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def requeue(session: AsyncSession, *, limit: int = 25) -> int:
    rows = await due(session, limit=limit)
    for row in rows:
        await session.execute(
            text(
                "UPDATE provisioning_commands SET status = 'queued', updated_at = now() "
                "WHERE id = :id AND status = 'dispatched'"
            ),
            {"id": str(row["id"])},
        )
    return len(rows)


async def fail_exhausted(session: AsyncSession) -> int:
    result = await session.execute(
        text(
            "UPDATE provisioning_commands SET status = 'failed', "
            "last_error = COALESCE(last_error, 'attempts exhausted'), updated_at = now() "
            "WHERE status IN ('queued','dispatched') AND attempts >= max_attempts"
        )
    )
    return int(result.rowcount or 0)
