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


@router.get("/invoices")


async def invoices() -> dict[str, object]:
    async with get_session_factory()() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT i.id, i.invoice_number, i.total_minor, i.amount_paid_minor, "
                    "i.status, i.period_start, i.period_end, i.due_at, t.name AS tenant_name "
                    "FROM public.platform_invoices i JOIN public.tenants t ON t.id=i.tenant_id "
                    "ORDER BY i.period_start DESC"
                )
            )
        ).mappings().all()
    return {"items": [dict(row) for row in rows]}
