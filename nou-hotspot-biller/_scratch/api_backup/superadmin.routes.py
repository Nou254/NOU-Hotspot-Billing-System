"""N.O.U. staff API: tenants, plans, invoices, revenue, enforcement."""

from __future__ import annotations

import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import NOU_ROLES, require_roles
from nou.core.database import get_session_factory
from nou.core.errors import ErrorCode, NouError
from nou.core.tenant_session import tenant_session
from nou.services import reporting
from nou.utils.time import utc_now

router = APIRouter(
    prefix="/superadmin",
    tags=["superadmin"],
    dependencies=[Depends(require_roles(*NOU_ROLES))],
)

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


@router.get("/plans")
async def plans() -> dict[str, object]:
    async with get_session_factory()() as session:
        rows = (
            await session.execute(text("SELECT * FROM public.plans ORDER BY monthly_fee_minor"))
        ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.post("/plans", status_code=201)
async def create_plan(payload: PlanCreate) -> dict[str, object]:
    plan_id = uuid.uuid4()
    async with get_session_factory()() as session:
        async with session.begin():
            await session.execute(
                text(
                    "INSERT INTO public.plans (id, code, name, monthly_fee_minor, "
                    "per_subscriber_fee_minor, included_subscribers, max_subscribers, "
                    "features, is_active, created_at, updated_at) VALUES (:id,:code,:name,"
                    ":monthly,:per,:included,:max,'{}'::jsonb,true,now(),now())"
                ),
                {
                    "id": str(plan_id),
                    "code": payload.code,
                    "name": payload.name,
                    "monthly": payload.monthly_fee_minor,
                    "per": payload.per_subscriber_fee_minor,
                    "included": payload.included_subscribers,
                    "max": payload.max_subscribers,
                },
            )
    return {"id": str(plan_id), **payload.model_dump()}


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


@router.get("/audit")
async def audit(limit: int = Query(default=100, ge=1, le=500)) -> dict[str, object]:
    async with get_session_factory()() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT id, actor_type, actor_id, tenant_id, action, entity_type, "
                    "created_at FROM public.audit_log ORDER BY created_at DESC LIMIT :limit"
                ),
                {"limit": limit},
            )
        ).mappings().all()
    return {"items": [dict(row) for row in rows]}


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
