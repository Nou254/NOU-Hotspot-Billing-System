"""Polling payments that never called back.

A mobile-money callback can be lost to a network partition after the customer's
money has already moved. The sweep asks the provider directly, and applies the
answer through the same function the webhook uses, so the outcome is identical.

Specification: Chapter 11 §11.6.
"""

from __future__ import annotations

import logging
import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.adapters.payment import AdapterError, PaymentStatus
from nou.services import payments
from nou.services.payment.callback import apply_trusted_event
from nou.utils.time import utc_now

logger = logging.getLogger(__name__)

MIN_AGE_SECONDS = 90
MAX_ATTEMPTS_PER_SWEEP = 25


async def pending_batch(
    session: AsyncSession, *, limit: int = MAX_ATTEMPTS_PER_SWEEP, min_age_seconds: int = MIN_AGE_SECONDS
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                """
                SELECT id, subscriber_id, subscription_id, package_version_id,
                       amount_minor, provider, provider_txn_id, status
                  FROM payment_transactions
                 WHERE status = 'pending'
                   AND provider_txn_id IS NOT NULL
                   AND initiated_at < now() - make_interval(secs => :age)
                 ORDER BY initiated_at
                 LIMIT :limit
                """
            ),
            {"age": min_age_seconds, "limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def verify_one(
    session: AsyncSession, *, tenant_id: uuid.UUID, payment: dict[str, Any]
) -> str:
    """Ask the provider about one payment; returns the resulting status."""
    adapter = payments.get_adapter()
    try:
        result = await adapter.query(str(payment["provider_txn_id"]))
    except AdapterError as exc:
        logger.warning("payment verify failed id=%s: %s", payment["id"], exc)
        return "unavailable"

    if result.status is PaymentStatus.PENDING:
        return "pending"

    await apply_trusted_event(
        session,
        tenant_id=tenant_id,
        payment=payment,
        status=result.status.value,
        amount_minor=result.amount_minor,
        raw={"verified_by": "sweep", "provider_status": result.status.value},
    )
    return result.status.value


async def verify_pending(
    session: AsyncSession, *, tenant_id: uuid.UUID, limit: int = MAX_ATTEMPTS_PER_SWEEP
) -> dict[str, int]:
    counts = {"checked": 0, "confirmed": 0, "failed": 0, "still_pending": 0, "unavailable": 0}
    for payment in await pending_batch(session, limit=limit):
        counts["checked"] += 1
        outcome = await verify_one(session, tenant_id=tenant_id, payment=payment)
        if outcome == "succeeded":
            counts["confirmed"] += 1
        elif outcome in {"failed", "cancelled", "reversed"}:
            counts["failed"] += 1
        elif outcome == "pending":
            counts["still_pending"] += 1
        else:
            counts["unavailable"] += 1
    return counts


async def confirm_manually(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    payment_id: uuid.UUID,
    reference: str,
    verified_by: uuid.UUID | None = None,
) -> dict[str, Any]:
    """Record a payment confirmed out of band (bank slip, provider portal).

    This is an audited operator action, never something a subscriber can do.
    """
    payment = (
        await session.execute(
            text("SELECT * FROM payment_transactions WHERE id = :id FOR UPDATE"),
            {"id": str(payment_id)},
        )
    ).mappings().first()
    if payment is None:
        raise LookupError("payment not found")
    result = await apply_trusted_event(
        session,
        tenant_id=tenant_id,
        payment=payment,
        status="succeeded",
        amount_minor=int(payment["amount_minor"]),
        raw={"verified_by": str(verified_by) if verified_by else None, "reference": reference},
    )
    return result


async def stale_pending_count(session: AsyncSession, *, minutes: int = 30) -> int:
    cutoff = utc_now() - timedelta(minutes=minutes)
    return int(
        (
            await session.execute(
                text(
                    "SELECT COUNT(*) FROM payment_transactions "
                    "WHERE status = 'pending' AND initiated_at < :cutoff"
                ),
                {"cutoff": cutoff},
            )
        ).scalar_one()
    )
