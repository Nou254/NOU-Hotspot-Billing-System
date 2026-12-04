"""Staff acting as a tenant, with an audit trail.

Impersonation is time-boxed and recorded before it is used. Every request made
under it carries the session id, so an action can be traced back to the person
who made it rather than the tenant it appeared to come from.

Specification: Chapter 2 §2.7.
"""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.database import coerce_binds
from nou.core.errors import ErrorCode, NouError
from nou.utils.time import utc_now

DEFAULT_MINUTES = 30
MAX_MINUTES = 240


async def start(
    session: AsyncSession,
    *,
    staff_id: uuid.UUID,
    tenant_id: uuid.UUID,
    reason: str,
    ticket_id: str | None = None,
    minutes: int = DEFAULT_MINUTES,
) -> dict[str, Any]:
    if not reason.strip():
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="A reason is required.")
    if minutes <= 0 or minutes > MAX_MINUTES:
        raise NouError(
            ErrorCode.VALIDATION_FAILED, detail=f"Session length must be 1–{MAX_MINUTES} minutes."
        )
    session_id = uuid.uuid4()
    expires_at = utc_now() + timedelta(minutes=minutes)
    await session.execute(
        text(
            "INSERT INTO impersonation_sessions "
            "(id, staff_id, tenant_id, ticket_id, reason, started_at, expires_at, actions_count, "
            "created_at, updated_at) "
            "VALUES (:id, :staff, :tenant, :ticket, :reason, now(), :expires, 0, now(), now())"
        ),
        {
            "id": str(session_id),
            "staff": str(staff_id),
            "tenant": str(tenant_id),
            "ticket": ticket_id,
            "reason": reason,
            "expires": expires_at,
        },
    )
    return {
        "id": str(session_id),
        "tenant_id": str(tenant_id),
        "expires_at": expires_at.isoformat(),
    }


async def active(session: AsyncSession, session_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT id, staff_id, tenant_id, reason, started_at, expires_at, ended_at, "
                "actions_count FROM impersonation_sessions WHERE id = :id"
            ),
            {"id": str(session_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Impersonation session not found.")
    if row["ended_at"] is not None:
        raise NouError(ErrorCode.UNAUTHORIZED, detail="Impersonation session has ended.")
    if row["expires_at"] <= utc_now():
        raise NouError(ErrorCode.UNAUTHORIZED, detail="Impersonation session has expired.")
    return dict(row)


async def record_action(session: AsyncSession, session_id: uuid.UUID) -> None:
    await session.execute(
        text(
            "UPDATE impersonation_sessions SET actions_count = actions_count + 1, "
            "updated_at = now() WHERE id = :id"
        ),
        {"id": str(session_id)},
    )


async def end(
    session: AsyncSession, *, session_id: uuid.UUID, ended_by: uuid.UUID | None = None
) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "UPDATE impersonation_sessions SET ended_at = now(), ended_by = :by, "
                "updated_at = now() WHERE id = :id AND ended_at IS NULL RETURNING id"
            ),
            {"id": str(session_id), "by": str(ended_by) if ended_by else None},
        )
    ).scalar_one_or_none()
    if row is None:
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Session already ended.")
    return {"id": str(session_id), "ended": True}


async def list_sessions(session: AsyncSession, *, tenant_id: uuid.UUID | None = None, limit: int = 100) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT s.id, s.staff_id, u.email AS staff_email, s.tenant_id, t.name AS tenant_name, "
                "s.reason, s.started_at, s.expires_at, s.ended_at, s.actions_count "
                "FROM impersonation_sessions s "
                "LEFT JOIN nou_staff u ON u.id = s.staff_id "
                "LEFT JOIN tenants t ON t.id = s.tenant_id "
                "WHERE (:tenant IS NULL OR s.tenant_id = :tenant) "
                "ORDER BY s.started_at DESC LIMIT :limit"
            ),
            coerce_binds({"tenant": tenant_id, "limit": limit}),
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def expire_stale(session: AsyncSession) -> int:
    result = await session.execute(
        text(
            "UPDATE impersonation_sessions SET ended_at = expires_at, updated_at = now() "
            "WHERE ended_at IS NULL AND expires_at <= now()"
        )
    )
    return int(result.rowcount or 0)
