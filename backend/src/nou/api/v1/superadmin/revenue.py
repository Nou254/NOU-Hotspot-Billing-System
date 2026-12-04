"""N.O.U. staff API: tenants, plans, invoices, revenue, enforcement."""


from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import require_roles
from nou.core.database import get_session_factory

NOU_WRITE = require_roles("nou_admin", "nou_superadmin")


class PlanCreate(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=80)
    monthly_fee_minor: int = Field(ge=0)
    per_subscriber_fee_minor: int = Field(ge=0, default=0)
    included_subscribers: int = Field(ge=0, default=0)
    max_subscribers: int = Field(ge=1, default=1_000)


class TenantStatusChange(BaseModel):
    reason: str = Field(min_length=4, max_length=255)


router = APIRouter()


@router.get("/revenue")


async def revenue() -> dict[str, object]:
    async with get_session_factory()() as session:
        invoices = (
            await session.execute(
                text(
                    "SELECT period_start, total_minor, amount_paid_minor, status "
                    "FROM public.platform_invoices WHERE status <> 'void' "
                    "ORDER BY period_start DESC LIMIT 12"
                )
            )
        ).mappings().all()
        per_tenant = (
            await session.execute(
                text(
                    "SELECT t.name, COALESCE(SUM(i.total_minor),0) AS billed, "
                    "COALESCE(SUM(i.amount_paid_minor),0) AS paid "
                    "FROM public.tenants t LEFT JOIN public.platform_invoices i ON i.tenant_id=t.id "
                    "GROUP BY t.name ORDER BY billed DESC"
                )
            )
        ).mappings().all()
    return {
        "invoices": [dict(row) for row in invoices],
        "by_tenant": [dict(row) for row in per_tenant],
    }
