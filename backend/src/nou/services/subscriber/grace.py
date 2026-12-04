"""Extending grace for a subscriber who is about to be cut off.

A grace extension is a bounded, audited concession: it moves ``grace_ends_at``
forward and records who granted it and why. It never turns an ended subscription
back on.

Specification: Chapter 9 §9.7.
"""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.services.subscriber import subscription as subscription_service
from nou.utils.time import utc_now

MAX_HOURS_PER_EXTENSION = 336


async def grant(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    subscription_id: uuid.UUID,
    hours: int,
    reason: str,
    granted_by: uuid.UUID | None = None,
) -> dict[str, Any]:
    if not 1 <= hours <= MAX_HOURS_PER_EXTENSION:
        raise NouError(
            ErrorCode.VALIDATION_FAILED,
            detail=f"A grace extension is 1 to {MAX_HOURS_PER_EXTENSION} hours.",
        )
    subscription = await subscription_service.get(session, subscription_id)
    state = str(subscription["state"])
    if state not in {"active", "grace"}:
        raise NouError(
            ErrorCode.INVALID_STATE_TRANSITION,
            detail="Only an active or in-grace subscription can be extended.",
        )

    now = utc_now()
    base = subscription["grace_ends_at"]
    if base is None or base < now:
        base = now
    ends_at = base + timedelta(hours=hours)

    if state == "active" and (subscription["current_period_end"] or now) > now:
        # Still inside the paid period: record the concession but do not shorten it.
        ends_at = max(ends_at, subscription["current_period_end"])
    await session.execute(
        text(
            "UPDATE subscriptions SET grace_ends_at = :ends_at, updated_at = now() "
            "WHERE id = :id"
        ),
        {"id": str(subscription_id), "ends_at": ends_at},
    )
    await session.execute(
        text(
            "INSERT INTO grace_extensions "
            "(id, subscription_id, hours, reason, granted_by, created_at, updated_at) "
            "VALUES (:id, :subscription, :hours, :reason, :by, now(), now())"
        ),
        {
            "id": str(uuid.uuid4()),
            "subscription": str(subscription_id),
            "hours": hours,
            "reason": reason,
            "by": str(granted_by) if granted_by else None,
        },
    )
    await subscription_service.record_transition(
        session,
        tenant_id=tenant_id,
        subscription_id=subscription_id,
        from_state=state,
        to_state=state,
        triggered_by="isp_staff",
        reason=f"grace_extension:{reason}",
        guards={"hours": hours, "grace_ends_at": ends_at.isoformat()},
        triggered_by_id=granted_by,
    )
    return {
        "subscription_id": str(subscription_id),
        "hours": hours,
        "grace_ends_at": ends_at.isoformat(),
    }


async def history(
    session: AsyncSession, subscription_id: uuid.UUID
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, hours, reason, granted_by, created_at FROM grace_extensions "
                "WHERE subscription_id = :id ORDER BY created_at DESC"
            ),
            {"id": str(subscription_id)},
        )
    ).mappings().all()
    return [dict(row) for row in rows]
