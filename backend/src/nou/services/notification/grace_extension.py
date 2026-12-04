"""Telling a subscriber their grace was extended, or that it is about to end.

The grant itself belongs to :mod:`nou.services.subscriber.grace`; this module only
turns it into a message, so an operator extending grace does not also have to
remember to send one.

Specification: Chapter 9 §9.7, Chapter 13 §13.3.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.services.notification import delivery


async def _subscription_contact(
    session: AsyncSession, subscription_id: uuid.UUID
) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT s.id, s.grace_ends_at, sub.msisdn, sub.name "
                "FROM subscriptions s JOIN subscribers sub ON sub.id = s.subscriber_id "
                "WHERE s.id = :id"
            ),
            {"id": str(subscription_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Subscription not found.")
    return dict(row)


async def notify_granted(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    subscription_id: uuid.UUID,
    hours: int,
    reason: str,
) -> dict[str, Any]:
    contact = await _subscription_contact(session, subscription_id)
    ends = contact["grace_ends_at"]
    return await delivery.send_template(
        session,
        tenant_id=tenant_id,
        recipient=str(contact["msisdn"]),
        subscriber_id=None,
        key="grace_extended",
        values={
            "name": contact["name"] or "there",
            "hours": hours,
            "period_end": ends.date().isoformat() if ends else "",
            "reason": reason,
        },
        fallback=(
            "Hi {{ name }}, we have extended your internet by {{ hours }} hours. "
            "It now runs until {{ period_end }}."
        ),
    )


async def notify_expiring(
    session: AsyncSession, *, tenant_id: uuid.UUID, subscription_id: uuid.UUID
) -> dict[str, Any]:
    contact = await _subscription_contact(session, subscription_id)
    ends = contact["grace_ends_at"]
    return await delivery.send_template(
        session,
        tenant_id=tenant_id,
        recipient=str(contact["msisdn"]),
        key="grace_expiring",
        values={
            "name": contact["name"] or "there",
            "period_end": ends.date().isoformat() if ends else "",
        },
        fallback=(
            "Hi {{ name }}, your grace period ends today. Renew now to avoid "
            "losing your connection."
        ),
    )
