"""Standing authorisations for automatic renewal.

A mandate stores a masked account and a channel reference, never a raw credential
or a full MSISDN. A cancelled mandate is final: the subscriber must re-authorise
before the next automatic charge.

Specification: Chapter 11 §11.8.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError


def mask_account(msisdn: str) -> str:
    digits = "".join(ch for ch in msisdn if ch.isdigit())
    return f"{digits[:6]}***{digits[-2:]}" if len(digits) >= 8 else "***"


async def create(
    session: AsyncSession, *, subscriber_id: uuid.UUID, channel_id: uuid.UUID, msisdn: str
) -> dict[str, Any]:
    existing = (
        await session.execute(
            text(
                "SELECT id FROM payment_mandates WHERE subscriber_id = :sub "
                "AND channel_id = :channel AND status = 'active'"
            ),
            {"sub": str(subscriber_id), "channel": str(channel_id)},
        )
    ).scalar_one_or_none()
    if existing:
        return {"id": str(existing), "status": "active", "masked_account": mask_account(msisdn)}

    mandate_id = uuid.uuid4()
    masked = mask_account(msisdn)
    await session.execute(
        text(
            "INSERT INTO payment_mandates "
            "(id, subscriber_id, channel_id, masked_account, status, created_at, updated_at) "
            "VALUES (:id, :sub, :channel, :masked, 'active', now(), now())"
        ),
        {
            "id": str(mandate_id),
            "sub": str(subscriber_id),
            "channel": str(channel_id),
            "masked": masked,
        },
    )
    return {"id": str(mandate_id), "status": "active", "masked_account": masked}


async def cancel(session: AsyncSession, *, mandate_id: uuid.UUID) -> dict[str, Any]:
    result = await session.execute(
        text(
            "UPDATE payment_mandates SET status = 'cancelled', cancelled_at = now(), "
            "updated_at = now() WHERE id = :id AND status = 'active'"
        ),
        {"id": str(mandate_id)},
    )
    if not result.rowcount:
        raise NouError(ErrorCode.NOT_FOUND, detail="Active mandate not found.")
    return {"id": str(mandate_id), "status": "cancelled"}


async def for_subscriber(session: AsyncSession, subscriber_id: uuid.UUID) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, channel_id, masked_account, status, cancelled_at, created_at "
                "FROM payment_mandates WHERE subscriber_id = :id ORDER BY created_at DESC"
            ),
            {"id": str(subscriber_id)},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def active_for_subscription(
    session: AsyncSession, subscription_id: uuid.UUID
) -> dict[str, Any] | None:
    row = (
        await session.execute(
            text(
                "SELECT m.id, m.channel_id, m.masked_account FROM payment_mandates m "
                "JOIN subscriptions s ON s.subscriber_id = m.subscriber_id "
                "WHERE s.id = :id AND m.status = 'active' "
                "ORDER BY m.created_at DESC LIMIT 1"
            ),
            {"id": str(subscription_id)},
        )
    ).mappings().first()
    return dict(row) if row else None
