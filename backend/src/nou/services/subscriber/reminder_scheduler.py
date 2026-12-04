"""Scheduling expiry reminders.

Reminders are scheduled when a subscription is activated and swept when they come
due. A reminder is sent at most once per period: the log table's unique key
``(subscription_id, kind, period_end)`` is the guarantee.

Specification: Chapter 13 §13.5.
"""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.services import lifecycle
from nou.utils.time import utc_now

DEFAULT_DAYS_BEFORE = 3


async def schedule_for(
    session: AsyncSession, *, subscription_id: uuid.UUID, days_before: int = DEFAULT_DAYS_BEFORE
) -> dict[str, Any]:
    row = (
        await session.execute(
            text("SELECT current_period_end FROM subscriptions WHERE id = :id"),
            {"id": str(subscription_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Subscription not found.")
    period_end = row["current_period_end"]
    if period_end is None:
        return {"scheduled": False, "reason": "no_period_end"}

    reminder_at = max(utc_now(), period_end - timedelta(days=days_before))
    await session.execute(
        text("UPDATE subscriptions SET next_reminder_at = :at, updated_at = now() WHERE id = :id"),
        {"id": str(subscription_id), "at": reminder_at},
    )
    return {"scheduled": True, "reminder_at": reminder_at.isoformat()}


async def cancel(session: AsyncSession, *, subscription_id: uuid.UUID) -> None:
    await session.execute(
        text("UPDATE subscriptions SET next_reminder_at = NULL, updated_at = now() WHERE id = :id"),
        {"id": str(subscription_id)},
    )


async def sweep(
    session: AsyncSession, *, tenant_id: uuid.UUID, limit: int = 50
) -> dict[str, int]:
    sent = await lifecycle.send_due_reminders(session, tenant_id=tenant_id, limit=limit)
    return {"sent": sent}


async def due_now(session: AsyncSession, *, limit: int = 50) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT s.id, s.current_period_end, sub.msisdn FROM subscriptions s "
                "JOIN subscribers sub ON sub.id = s.subscriber_id "
                "WHERE s.state = 'active' AND s.next_reminder_at IS NOT NULL "
                "AND s.next_reminder_at <= now() ORDER BY s.next_reminder_at LIMIT :limit"
            ),
            {"limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]
