"""N.O.U. staff API: tenants, plans, invoices, revenue, enforcement."""


from __future__ import annotations

import uuid
from datetime import timedelta

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import require_roles
from nou.core.database import get_session_factory
from nou.core.errors import ErrorCode, NouError
from nou.core.tenant_session import tenant_session
from nou.services import reporting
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


@router.get("/tenants")


async def tenants() -> dict[str, object]:
    async with get_session_factory()() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT t.id, t.subdomain, t.name, t.status, t.contact_email, "
                    "t.created_at, p.name AS plan_name FROM public.tenants t "
                    "LEFT JOIN public.plans p ON p.id = t.plan_id ORDER BY t.created_at DESC"
                )
            )
        ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.get("/tenants/{tenant_id}")


async def tenant_detail(tenant_id: uuid.UUID) -> dict[str, object]:
    async with get_session_factory()() as session:
        row = (
            await session.execute(
                text(
                    "SELECT t.*, p.name AS plan_name FROM public.tenants t "
                    "LEFT JOIN public.plans p ON p.id = t.plan_id WHERE t.id = :id"
                ),
                {"id": str(tenant_id)},
            )
        ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Tenant not found.")
    async with tenant_session(tenant_id) as session:
        stats = (
            await session.execute(
                text(
                    "SELECT state, COUNT(*) FROM subscriptions GROUP BY state"
                )
            )
        ).mappings().all()
        revenue = (
            await session.execute(
                text(
                    "SELECT COALESCE(SUM(amount_minor),0) FROM payment_transactions "
                    "WHERE status='succeeded' AND verified_at >= now() - interval '30 days'"
                )
            )
        ).scalar_one()
    return {
        **dict(row),
        "subscriptions": {row["state"]: int(row["count"]) for row in stats},
        "revenue_30d_minor": int(revenue),
    }


@router.post("/tenants/{tenant_id}/suspend")


async def suspend_tenant(
    tenant_id: uuid.UUID, payload: TenantStatusChange
) -> dict[str, object]:
    async with get_session_factory()() as session:
        async with session.begin():
            result = await session.execute(
                text(
                    "UPDATE public.tenants SET status='suspended', suspended_at=now(), "
                    "updated_at=now() WHERE id=:id AND status='active'"
                ),
                {"id": str(tenant_id)},
            )
            await session.execute(
                text(
                    "INSERT INTO public.audit_log (id, actor_type, actor_id, tenant_id, action, "
                    "entity_type, entity_id, before, after, created_at) VALUES "
                    "(:id,'nou_staff','api',:tenant,'tenant.suspended','tenant',:tenant, "
                    "'{}'::jsonb, CAST(:after AS jsonb), now())"
                ),
                {
                    "id": str(uuid.uuid4()),
                    "tenant": str(tenant_id),
                    "after": f'{{"reason": "{payload.reason}"}}',
                },
            )
    if result.rowcount == 0:
        raise NouError(ErrorCode.CONFLICT, detail="Tenant is not active.")
    return {"tenant_id": str(tenant_id), "status": "suspended"}


@router.post("/tenants/{tenant_id}/reactivate")


async def reactivate_tenant(tenant_id: uuid.UUID) -> dict[str, object]:
    async with get_session_factory()() as session:
        async with session.begin():
            await session.execute(
                text(
                    "UPDATE public.tenants SET status='active', suspended_at=NULL, "
                    "updated_at=now() WHERE id=:id"
                ),
                {"id": str(tenant_id)},
            )
    return {"tenant_id": str(tenant_id), "status": "active"}


@router.get("/tenants/{tenant_id}/revenue")


async def tenant_revenue(tenant_id: uuid.UUID) -> dict[str, object]:
    async with tenant_session(tenant_id) as session:
        start, end = reporting.period_bounds()
        summary = await reporting.revenue_summary(session, period_start=start, period_end=end)
        trend = await reporting.monthly_trend(session, months=6)
    return {"summary": summary, "trend": trend}


@router.get("/tenants/{tenant_id}/onboarding-progress")


async def onboarding_progress(tenant_id: uuid.UUID) -> dict[str, object]:
    checks = {
        "router_enrolled": False,
        "payment_channel_verified": False,
        "package_created": False,
        "subscriber_created": False,
    }
    async with tenant_session(tenant_id) as session:
        checks["router_enrolled"] = bool(
            (await session.execute(text("SELECT COUNT(*) FROM routers"))).scalar_one()
        )
        checks["payment_channel_verified"] = bool(
            (
                await session.execute(
                    text("SELECT COUNT(*) FROM payment_channels WHERE status='verified'")
                )
            ).scalar_one()
        )
        checks["package_created"] = bool(
            (await session.execute(text("SELECT COUNT(*) FROM packages"))).scalar_one()
        )
        checks["subscriber_created"] = bool(
            (await session.execute(text("SELECT COUNT(*) FROM subscribers"))).scalar_one()
        )
    completed = sum(1 for value in checks.values() if value)
    return {
        "checks": checks,
        "completed": completed,
        "total": len(checks),
        "percent": round(completed / len(checks) * 100),
        "next_deadline": (utc_now() + timedelta(days=30)).isoformat(),
    }
