"""Credits and write-offs against a platform invoice.

An adjustment is a signed amount: negative reduces what the tenant owes. Applying
it changes the invoice balance and records who did it, because money moving has to
be attributable.

Specification: Chapter 4 §4.7.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.database import coerce_binds
from nou.core.errors import ErrorCode, NouError


async def create(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    invoice_id: uuid.UUID,
    amount_minor: int,
    reason: str,
    created_by: uuid.UUID | None = None,
) -> dict[str, Any]:
    if amount_minor == 0:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="Adjustment cannot be zero.")
    invoice = (
        await session.execute(
            text("SELECT id, status, total_minor FROM platform_invoices WHERE id = :id"),
            {"id": str(invoice_id)},
        )
    ).mappings().first()
    if invoice is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Invoice not found.")
    if str(invoice["status"]) in {"paid", "void"}:
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Invoice is closed.")

    adjustment_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO adjustments "
            "(id, tenant_id, invoice_id, amount_minor, reason, created_by, applied_at, "
            "created_at, updated_at) "
            "VALUES (:id, :tenant, :invoice, :amount, :reason, :by, now(), now(), now())"
        ),
        {
            "id": str(adjustment_id),
            "tenant": str(tenant_id),
            "invoice": str(invoice_id),
            "amount": amount_minor,
            "reason": reason,
            "by": str(created_by) if created_by else None,
        },
    )
    await session.execute(
        text(
            "UPDATE platform_invoices SET total_minor = total_minor + :amount, "
            "subtotal_minor = subtotal_minor + :amount, updated_at = now() WHERE id = :id"
        ),
        {"id": str(invoice_id), "amount": amount_minor},
    )
    return {"id": str(adjustment_id), "invoice_id": str(invoice_id), "amount_minor": amount_minor}


async def list_adjustments(
    session: AsyncSession, *, tenant_id: uuid.UUID | None = None, limit: int = 100
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT a.id, a.invoice_id, i.invoice_number, a.amount_minor, a.reason, "
                "a.created_by, a.applied_at, a.created_at FROM adjustments a "
                "LEFT JOIN platform_invoices i ON i.id = a.invoice_id "
                "WHERE (:tenant IS NULL OR a.tenant_id = :tenant) "
                "ORDER BY a.created_at DESC LIMIT :limit"
            ),
            coerce_binds({"tenant": tenant_id, "limit": limit}),
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def total_for(session: AsyncSession, invoice_id: uuid.UUID) -> int:
    return int(
        (
            await session.execute(
                text(
                    "SELECT COALESCE(SUM(amount_minor), 0) FROM adjustments "
                    "WHERE invoice_id = :id AND applied_at IS NOT NULL"
                ),
                {"id": str(invoice_id)},
            )
        ).scalar_one()
    )
