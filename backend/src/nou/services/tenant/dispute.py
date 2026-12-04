"""An ISP contesting a platform invoice.

An open dispute pauses enforcement for that invoice until it is resolved, so the
dispute path is the pressure valve that keeps a billing error from suspending a
paying customer.

Specification: Chapter 4 §4.8.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.database import coerce_binds
from nou.core.errors import ErrorCode, NouError


async def open_dispute(
    session: AsyncSession,
    *,
    invoice_id: uuid.UUID,
    tenant_id: uuid.UUID,
    reason: str,
    opened_by: uuid.UUID | None = None,
) -> dict[str, Any]:
    existing = (
        await session.execute(
            text(
                "SELECT id FROM invoice_disputes WHERE invoice_id = :id AND status = 'open'"
            ),
            {"id": str(invoice_id)},
        )
    ).scalar_one_or_none()
    if existing:
        raise NouError(ErrorCode.ALREADY_EXISTS, detail="That invoice is already disputed.")
    dispute_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO invoice_disputes "
            "(id, invoice_id, tenant_id, status, reason, opened_by, created_at, updated_at) "
            "VALUES (:id, :invoice, :tenant, 'open', :reason, :by, now(), now())"
        ),
        {
            "id": str(dispute_id),
            "invoice": str(invoice_id),
            "tenant": str(tenant_id),
            "reason": reason,
            "by": str(opened_by) if opened_by else None,
        },
    )
    return {"id": str(dispute_id), "status": "open"}


async def resolve(
    session: AsyncSession,
    *,
    dispute_id: uuid.UUID,
    resolution: str,
    status: str = "resolved",
    resolved_by: uuid.UUID | None = None,
) -> dict[str, Any]:
    if status not in {"resolved", "rejected"}:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="Resolution must be resolved or rejected.")
    row = (
        await session.execute(
            text(
                "UPDATE invoice_disputes SET status = :status, resolution = :resolution, "
                "resolved_by = :by, resolved_at = now(), updated_at = now() "
                "WHERE id = :id AND status = 'open' RETURNING id, invoice_id"
            ),
            {
                "id": str(dispute_id),
                "status": status,
                "resolution": resolution,
                "by": str(resolved_by) if resolved_by else None,
            },
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Dispute is already closed.")
    return {"id": str(row["id"]), "invoice_id": str(row["invoice_id"]), "status": status}


async def list_disputes(
    session: AsyncSession, *, status: str | None = None, limit: int = 100
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT d.id, d.invoice_id, i.invoice_number, d.tenant_id, t.name AS tenant_name, "
                "d.status, d.reason, d.resolution, d.opened_by, d.resolved_at, d.created_at "
                "FROM invoice_disputes d "
                "JOIN platform_invoices i ON i.id = d.invoice_id "
                "JOIN tenants t ON t.id = d.tenant_id "
                "WHERE (:status IS NULL OR d.status = :status) "
                "ORDER BY d.created_at DESC LIMIT :limit"
            ),
            coerce_binds({"status": status, "limit": limit}),
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def is_open(session: AsyncSession, invoice_id: uuid.UUID) -> bool:
    return (
        await session.execute(
            text("SELECT 1 FROM invoice_disputes WHERE invoice_id = :id AND status = 'open'"),
            {"id": str(invoice_id)},
        )
    ).scalar_one_or_none() is not None
