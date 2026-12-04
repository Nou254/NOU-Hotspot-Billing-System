"""N.O.U. staff API: tenants, plans, invoices, revenue, enforcement."""


from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import require_roles
from nou.core.database import get_session_factory
from nou.utils.time import utc_now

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


@router.get("/dashboard")


async def dashboard() -> dict[str, object]:
    async with get_session_factory()() as session:
        tenants = (
            await session.execute(
                text("SELECT status, COUNT(*) FROM public.tenants GROUP BY status")
            )
        ).mappings().all()
        invoices = (
            await session.execute(
                text(
                    "SELECT COALESCE(SUM(total_minor),0) AS billed, "
                    "COALESCE(SUM(amount_paid_minor),0) AS paid FROM public.platform_invoices "
                    "WHERE status <> 'void'"
                )
            )
        ).mappings().one()
        overdue = (
            await session.execute(
                text(
                    "SELECT COUNT(*) FROM public.platform_invoices "
                    "WHERE status IN ('issued','partially_paid','overdue') AND due_at < now()"
                )
            )
        ).scalar_one()
    return {
        "tenants": {row["status"]: int(row["count"]) for row in tenants},
        "billed_minor": int(invoices["billed"]),
        "collected_minor": int(invoices["paid"]),
        "outstanding_minor": int(invoices["billed"]) - int(invoices["paid"]),
        "overdue_invoices": int(overdue),
        "generated_at": utc_now().isoformat(),
    }
