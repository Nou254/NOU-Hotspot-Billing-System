"""Refunds against a settled payment.

A refund can never exceed what is left of the original payment after earlier
refunds. Requesting and approving are separate steps so the same person cannot
quietly move money out.

Specification: Chapter 11 §11.9.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError


async def refundable_minor(session: AsyncSession, payment_id: uuid.UUID) -> int:
    row = (
        await session.execute(
            text(
                """
                SELECT p.amount_minor - COALESCE((
                    SELECT SUM(r.amount_minor) FROM refund_requests r
                     WHERE r.payment_id = p.id AND r.status IN ('requested','approved','processed')
                ), 0) AS remaining
                  FROM payment_transactions p
                 WHERE p.id = :id AND p.status = 'succeeded'
                """
            ),
            {"id": str(payment_id)},
        )
    ).scalar_one_or_none()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Settled payment not found.")
    return max(0, int(row))


async def request(
    session: AsyncSession,
    *,
    payment_id: uuid.UUID,
    amount_minor: int,
    reason: str,
    requested_by: uuid.UUID | None = None,
) -> dict[str, Any]:
    remaining = await refundable_minor(session, payment_id)
    if amount_minor < 1:
        raise NouError(ErrorCode.INVALID_AMOUNT, detail="Refund must be positive.")
    if amount_minor > remaining:
        raise NouError(
            ErrorCode.INVALID_AMOUNT,
            detail=f"Refund exceeds the refundable balance of {remaining} cents.",
        )
    refund_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO refund_requests "
            "(id, payment_id, amount_minor, reason, status, requested_by, created_at, updated_at) "
            "VALUES (:id, :payment, :amount, :reason, 'requested', :by, now(), now())"
        ),
        {
            "id": str(refund_id),
            "payment": str(payment_id),
            "amount": amount_minor,
            "reason": reason,
            "by": str(requested_by) if requested_by else None,
        },
    )
    return {
        "id": str(refund_id),
        "payment_id": str(payment_id),
        "amount_minor": amount_minor,
        "status": "requested",
    }


async def approve(
    session: AsyncSession, *, refund_id: uuid.UUID, approved_by: uuid.UUID | None = None
) -> dict[str, Any]:
    result = await session.execute(
        text(
            "UPDATE refund_requests SET status = 'approved', approved_by = :by, "
            "updated_at = now() WHERE id = :id AND status = 'requested'"
        ),
        {"id": str(refund_id), "by": str(approved_by) if approved_by else None},
    )
    if not result.rowcount:
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Refund is not awaiting approval.")
    return {"id": str(refund_id), "status": "approved"}


async def process(session: AsyncSession, *, refund_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "UPDATE refund_requests SET status = 'processed', processed_at = now(), "
                "updated_at = now() WHERE id = :id AND status = 'approved' "
                "RETURNING id, payment_id, amount_minor"
            ),
            {"id": str(refund_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Refund is not approved.")
    await session.execute(
        text(
            "UPDATE payment_transactions SET status = 'reversed', updated_at = now() "
            "WHERE id = :id AND status = 'succeeded'"
        ),
        {"id": str(row["payment_id"])},
    )
    return {"id": str(row["id"]), "status": "processed", "amount_minor": int(row["amount_minor"])}


async def list_refunds(session: AsyncSession, *, limit: int = 50) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT r.id, r.payment_id, r.amount_minor, r.status, r.reason, "
                "r.requested_by, r.processed_at, r.created_at "
                "FROM refund_requests r ORDER BY r.created_at DESC LIMIT :limit"
            ),
            {"limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]
