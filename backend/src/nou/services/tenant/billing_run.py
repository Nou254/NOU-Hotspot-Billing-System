"""The monthly run that turns usage into invoices.

One run is one billing period. It is safe to re-run: a tenant that already has an
invoice for the period is skipped, so a retry after a partial failure does not
double-bill.

Specification: Chapter 4 §4.6.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.database import coerce_binds
from nou.core.errors import ErrorCode, NouError
from nou.services.tenant import invoice as invoice_service
from nou.services.tenant import plan_catalog
from nou.utils.time import utc_now


async def open_period(
    session: AsyncSession, *, tenant_id: uuid.UUID, period_start: date, period_end: date
) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT id FROM billing_periods WHERE tenant_id = :tenant "
                "AND period_start = :start"
            ),
            {"tenant": str(tenant_id), "start": period_start},
        )
    ).scalar_one_or_none()
    if row:
        return {"id": str(row), "status": "existing"}
    period_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO billing_periods "
            "(id, tenant_id, period_start, period_end, status, created_at, updated_at) "
            "VALUES (:id, :tenant, :start, :end, 'open', now(), now())"
        ),
        {"id": str(period_id), "tenant": str(tenant_id), "start": period_start, "end": period_end},
    )
    return {"id": str(period_id), "status": "open"}


async def active_subscribers(session: AsyncSession, tenant_id: uuid.UUID) -> int:
    """Read the latest snapshot; the platform never queries inside a tenant schema."""
    row = (
        await session.execute(
            text(
                "SELECT metrics FROM snapshots WHERE tenant_id = :id "
                "ORDER BY period_end DESC LIMIT 1"
            ),
            {"id": str(tenant_id)},
        )
    ).scalar_one_or_none()
    if not row:
        return 0
    metrics = row if isinstance(row, dict) else __import__("json").loads(row)
    return int(metrics.get("active_subscribers", 0))


async def bill_tenant(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    period_start: date,
    period_end: date,
) -> dict[str, Any]:
    tenant = (
        await session.execute(
            text("SELECT id, status, plan_id FROM tenants WHERE id = :id"),
            {"id": str(tenant_id)},
        )
    ).mappings().first()
    if tenant is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Tenant not found.")
    if str(tenant["status"]) == "archived":
        return {"tenant_id": str(tenant_id), "skipped": "archived"}
    if not tenant["plan_id"]:
        return {"tenant_id": str(tenant_id), "skipped": "no plan"}

    already = (
        await session.execute(
            text(
                "SELECT id, invoice_number FROM platform_invoices WHERE tenant_id = :tenant "
                "AND period_start = :start AND status <> 'void'"
            ),
            {"tenant": str(tenant_id), "start": period_start},
        )
    ).mappings().first()
    if already:
        return {
            "tenant_id": str(tenant_id),
            "skipped": "already invoiced",
            "invoice_number": str(already["invoice_number"]),
        }

    plan = await plan_catalog.get(session, uuid.UUID(str(tenant["plan_id"])))
    subscribers = await active_subscribers(session, tenant_id)
    entries: list[dict[str, Any]] = [
        {
            "kind": "base_fee",
            "quantity": 1,
            "unit_amount_minor": int(plan["monthly_fee_minor"]),
            "amount_minor": int(plan["monthly_fee_minor"]),
            "description": f"{plan['name']} base fee",
        }
    ]
    billable = max(0, subscribers - int(plan["included_subscribers"]))
    if billable and int(plan["per_subscriber_fee_minor"]):
        per = int(plan["per_subscriber_fee_minor"])
        entries.append(
            {
                "kind": "subscriber_fee",
                "quantity": billable,
                "unit_amount_minor": per,
                "amount_minor": billable * per,
                "description": f"{billable} subscribers above allowance",
            }
        )
    invoice = await invoice_service.create(
        session,
        tenant_id=tenant_id,
        period_start=period_start,
        period_end=period_end,
        fee_entries=entries,
    )
    await session.execute(
        text(
            "UPDATE billing_periods SET totals = CAST(:totals AS jsonb), updated_at = now() "
            "WHERE tenant_id = :tenant AND period_start = :start"
        ),
        {
            "tenant": str(tenant_id),
            "start": period_start,
            "totals": __import__("json").dumps(
                {"invoiced_minor": invoice["total_minor"], "subscribers": subscribers}
            ),
        },
    )
    return {"tenant_id": str(tenant_id), "invoice_number": invoice["invoice_number"]}


async def run(
    session: AsyncSession, *, period_start: date, period_end: date, dry_run: bool = False
) -> dict[str, Any]:
    tenants = (
        await session.execute(
            text(
                "SELECT id FROM tenants WHERE status IN ('active','suspended') "
                "AND archived_at IS NULL ORDER BY created_at"
            )
        )
    ).scalars().all()
    results: list[dict[str, Any]] = []
    billed = 0
    for tenant_id in tenants:
        if dry_run:
            results.append({"tenant_id": str(tenant_id), "dry_run": True})
            continue
        outcome = await bill_tenant(
            session,
            tenant_id=uuid.UUID(str(tenant_id)),
            period_start=period_start,
            period_end=period_end,
        )
        results.append(outcome)
        if "invoice_number" in outcome and "skipped" not in outcome:
            billed += 1
    return {"tenants": len(tenants), "billed": billed, "results": results}


async def close_period(session: AsyncSession, *, period_id: uuid.UUID, closed_by: uuid.UUID | None) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "UPDATE billing_periods SET status = 'closed', closed_at = now(), "
                "closed_by = :by, updated_at = now() WHERE id = :id AND status = 'open' "
                "RETURNING id, period_start"
            ),
            {"id": str(period_id), "by": str(closed_by) if closed_by else None},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Period is not open.")
    return {"id": str(row["id"]), "status": "closed", "closed_at": utc_now().isoformat()}


async def periods(session: AsyncSession, *, tenant_id: uuid.UUID | None = None) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, tenant_id, period_start, period_end, status, totals, closed_at "
                "FROM billing_periods WHERE (:tenant IS NULL OR tenant_id = :tenant) "
                "ORDER BY period_start DESC"
            ),
            coerce_binds({"tenant": tenant_id}),
        )
    ).mappings().all()
    return [dict(row) for row in rows]
