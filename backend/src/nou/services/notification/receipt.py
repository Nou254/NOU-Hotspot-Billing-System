"""Provider receipts for messages we already sent.

A receipt only ever moves a delivery forward: ``sent`` becomes ``delivered`` or
``failed``, and a late ``delivered`` for a message we marked failed is accepted
because the provider is the authority on its own network.

Specification: Chapter 13 §13.5.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

TERMINAL = {"delivered", "failed", "rejected", "expired"}


async def apply(
    session: AsyncSession, *, provider_message_id: str, status: str, reason: str | None = None
) -> dict[str, Any]:
    if status not in TERMINAL:
        raise ValueError(f"unknown receipt status {status}")
    row = (
        await session.execute(
            text(
                "UPDATE notification_deliveries "
                "SET status = :status, error = CASE WHEN :status = 'delivered' THEN NULL "
                "ELSE COALESCE(:reason, error) END, updated_at = now() "
                "WHERE provider_message_id = :pid "
                "RETURNING id, status, recipient"
            ),
            {"status": status, "reason": reason, "pid": provider_message_id},
        )
    ).mappings().first()
    if row is None:
        return {"matched": False, "provider_message_id": provider_message_id}
    return {
        "matched": True,
        "delivery_id": str(row["id"]),
        "status": str(row["status"]),
        "recipient": str(row["recipient"]),
    }


async def pending_count(session: AsyncSession, *, hours: int = 24) -> int:
    return int(
        (
            await session.execute(
                text(
                    "SELECT COUNT(*) FROM notification_deliveries WHERE status = 'sent' "
                    "AND sent_at > now() - make_interval(hours => :hours)"
                ),
                {"hours": hours},
            )
        ).scalar_one()
    )


async def for_delivery(session: AsyncSession, delivery_id: uuid.UUID) -> dict[str, Any] | None:
    row = (
        await session.execute(
            text(
                "SELECT id, status, provider_message_id, sent_at, error "
                "FROM notification_deliveries WHERE id = :id"
            ),
            {"id": str(delivery_id)},
        )
    ).mappings().first()
    return dict(row) if row else None
