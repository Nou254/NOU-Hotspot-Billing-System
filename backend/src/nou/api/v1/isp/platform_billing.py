"""The ISP's own platform billing with N.O.U.

This is Ledger 2 only: platform invoices addressed to the tenant. Subscriber
money never appears here, and the tenant filter is explicit on every query.

Specification: Chapter 4 §4.5, Chapter 8 §8.4.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.core.database import get_session_factory
from nou.core.errors import ErrorCode, NouError
from nou.core.security.jwt import SessionClaims
from nou.services.tenant import invoice as invoice_service

ISP_ADMIN = require_roles("isp_owner", "isp_admin")
router = APIRouter(prefix="/platform", tags=["isp"])


@router.get("/invoices")
async def platform_invoices(
    status: str | None = Query(default=None),
    limit: int = Query(50, ge=1, le=200),
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    async with get_session_factory()() as session:
        items = await invoice_service.list_invoices(
            session, status=status, tenant_id=context.tenant.id, limit=limit
        )
    return {"items": items}


@router.get("/summary")
async def platform_summary(
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    async with get_session_factory()() as session:
        row = (
            await session.execute(
                text(
                    "SELECT COALESCE(SUM(total_minor), 0) AS billed_minor, "
                    "COALESCE(SUM(amount_paid_minor), 0) AS paid_minor, "
                    "COALESCE(SUM(total_minor - amount_paid_minor), 0) AS outstanding_minor, "
                    "COUNT(*) FILTER (WHERE status IN ('issued','partially_paid')) "
                    "AS open_invoices "
                    "FROM public.platform_invoices WHERE tenant_id = :tenant"
                ),
                {"tenant": str(context.tenant.id)},
            )
        ).mappings().one()
    return dict(row)


@router.get("/invoices/{invoice_id}")
async def platform_invoice_detail(
    invoice_id: uuid.UUID,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    async with get_session_factory()() as session:
        invoice = await invoice_service.get(session, invoice_id)
    if str(invoice["tenant_id"]) != str(context.tenant.id):
        # Cross-tenant reads are indistinguishable from missing rows.
        raise NouError(ErrorCode.NOT_FOUND, detail="Invoice not found.")
    return invoice
