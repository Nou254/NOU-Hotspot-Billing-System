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


@router.post("/enforcement/run")


async def enforcement() -> dict[str, object]:
    """Evaluate Day 31 block / Day 60 suspend for every active tenant."""
    results: dict[str, int] = {"blocked": 0, "suspended": 0}
    async with get_session_factory()() as session:
        tenants = (
            await session.execute(
                text("SELECT id FROM public.tenants WHERE status IN ('active','suspended')")
            )
        ).scalars().all()
        overdue = (
            await session.execute(
                text(
                    "SELECT tenant_id, MIN(due_at) AS oldest FROM public.platform_invoices "
                    "WHERE status IN ('issued','partially_paid','overdue') GROUP BY tenant_id"
                )
            )
        ).mappings().all()
    oldest = {str(row["tenant_id"]): row["oldest"] for row in overdue}

    now = utc_now()
    for tenant_id in tenants:
        due = oldest.get(str(tenant_id))
        if due is None:
            continue
        days = (now - due).days
        if days >= 60:
            async with get_session_factory()() as session:
                async with session.begin():
                    await session.execute(
                        text(
                            "UPDATE public.tenants SET status='suspended', suspended_at=now(), "
                            "updated_at=now() WHERE id=:id"
                        ),
                        {"id": str(tenant_id)},
                    )
            results["suspended"] += 1
        elif days >= 31:
            results["blocked"] += 1
    return results
