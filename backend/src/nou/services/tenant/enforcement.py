"""What happens when an ISP stops paying.

Suspension is reversible; archiving is not. A tenant is never suspended for an
invoice that is still inside its dispute window.

Specification: Chapter 4 §4.9.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.services.tenant import onboarding

DEFAULT_GRACE_DAYS = 7


async def candidates(session: AsyncSession, *, grace_days: int = DEFAULT_GRACE_DAYS) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT i.id AS invoice_id, i.invoice_number, i.tenant_id, t.name AS tenant_name, "
                "i.total_minor - i.amount_paid_minor AS balance_minor, i.due_at, "
                "i.due_at + make_interval(days => :grace) AS enforce_after "
                "FROM platform_invoices i JOIN tenants t ON t.id = i.tenant_id "
                "WHERE i.status IN ('issued','partially_paid') AND i.total_minor > i.amount_paid_minor "
                "AND i.due_at + make_interval(days => :grace) < now() "
                "AND t.status = 'active' "
                "AND NOT EXISTS (SELECT 1 FROM invoice_disputes d "
                "  WHERE d.invoice_id = i.id AND d.status = 'open') "
                "ORDER BY i.due_at"
            ),
            {"grace": grace_days},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def suspend(session: AsyncSession, *, tenant_id: uuid.UUID, reason: str) -> dict[str, Any]:
    tenant = await onboarding.get(session, tenant_id)
    if str(tenant["status"]) != "active":
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Only active tenants can be suspended.")
    return await onboarding.set_status(
        session, tenant_id=tenant_id, status="suspended", reason=reason
    )


async def restore(session: AsyncSession, *, tenant_id: uuid.UUID, reason: str = "payment received") -> dict[str, Any]:
    tenant = await onboarding.get(session, tenant_id)
    if str(tenant["status"]) != "suspended":
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Tenant is not suspended.")
    unpaid = (
        await session.execute(
            text(
                "SELECT COALESCE(SUM(total_minor - amount_paid_minor), 0) FROM platform_invoices "
                "WHERE tenant_id = :id AND status IN ('issued','partially_paid')"
            ),
            {"id": str(tenant_id)},
        )
    ).scalar_one()
    if int(unpaid) > 0:
        raise NouError(
            ErrorCode.CONFLICT, detail="Tenant still owes money; record the payment first."
        )
    return await onboarding.set_status(session, tenant_id=tenant_id, status="active", reason=reason)


async def archive(session: AsyncSession, *, tenant_id: uuid.UUID, reason: str) -> dict[str, Any]:
    return await onboarding.set_status(
        session, tenant_id=tenant_id, status="archived", reason=reason
    )


async def run(
    session: AsyncSession, *, grace_days: int = DEFAULT_GRACE_DAYS, dry_run: bool = False
) -> dict[str, Any]:
    rows = await candidates(session, grace_days=grace_days)
    suspended: list[str] = []
    for row in rows:
        if dry_run:
            continue
        await onboarding.set_status(
            session,
            tenant_id=uuid.UUID(str(row["tenant_id"])),
            status="suspended",
            reason=f"invoice {row['invoice_number']} overdue",
        )
        suspended.append(str(row["tenant_id"]))
    return {"candidates": len(rows), "suspended": suspended, "dry_run": dry_run}
