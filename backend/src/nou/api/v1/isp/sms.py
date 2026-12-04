"""SMS operations for the ISP: send, inspect, and keep within budget.

Sending consumes the period budget and records usage; the budget row is the
single place a monthly cap is enforced.

Specification: Chapter 13 §13.2-13.5.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant
from nou.core.security.jwt import SessionClaims
from nou.services.notification import delivery

ISP_WRITE = require_roles("isp_owner", "isp_admin")
router = APIRouter(prefix="/sms", tags=["isp"])


class SmsSend(BaseModel):
    recipient: str = Field(min_length=7, max_length=20)
    body: str = Field(min_length=1, max_length=1600)
    template_key: str | None = None


class BudgetUpdate(BaseModel):
    limit_segments: int = Field(ge=0, le=10_000_000)


@router.get("/deliveries")
async def deliveries(
    status: str | None = Query(default=None),
    limit: int = Query(50, ge=1, le=200),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    return {"items": await delivery.recent(context.session, limit=limit, status=status)}


@router.post("/send", status_code=201)
async def send_sms(
    payload: SmsSend,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_WRITE),
) -> dict[str, object]:
    result = await delivery.send(
        context.session,
        tenant_id=context.tenant.id,
        recipient=payload.recipient,
        body=payload.body,
        template_key=payload.template_key,
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="sms.sent",
        entity_type="notification_delivery",
        entity_id=str(result["delivery_id"]),
        after={"segments": result["segments"]},
    )
    return result


@router.get("/budget")
async def budget(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    row = (
        await context.session.execute(
            text(
                "SELECT id, period_start, period_end, limit_segments, used_segments "
                "FROM sms_budgets WHERE period_start <= now() AND period_end >= now() "
                "ORDER BY period_start DESC LIMIT 1"
            )
        )
    ).mappings().first()
    if row is None:
        return {"period_start": None, "limit_segments": None, "used_segments": 0}
    return dict(row)


@router.put("/budget")
async def set_budget(
    payload: BudgetUpdate,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_WRITE),
) -> dict[str, object]:
    row = (
        await context.session.execute(
            text(
                "INSERT INTO sms_budgets "
                "(id, period_start, period_end, limit_segments, used_segments, "
                "created_at, updated_at) "
                "VALUES (gen_random_uuid(), date_trunc('month', now()), "
                "date_trunc('month', now()) + interval '1 month', :limit, 0, now(), now()) "
                "ON CONFLICT (period_start) DO UPDATE SET "
                "limit_segments = EXCLUDED.limit_segments, updated_at = now() "
                "RETURNING id, period_start, period_end, limit_segments, used_segments"
            ),
            {"limit": payload.limit_segments},
        )
    ).mappings().one()
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="sms.budget_updated",
        entity_type="sms_budget",
        entity_id=str(row["id"]),
        after={"limit_segments": payload.limit_segments},
    )
    return dict(row)


@router.get("/usage")
async def usage(
    limit: int = Query(100, ge=1, le=500),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT purpose, SUM(segments) AS segments, "
                "SUM(cost_minor) AS cost_minor "
                "FROM sms_usage WHERE sent_at >= date_trunc('month', now()) "
                "GROUP BY purpose ORDER BY cost_minor DESC LIMIT :limit"
            ),
            {"limit": limit},
        )
    ).mappings().all()
    total = sum(int(row["segments"]) for row in rows)
    return {"items": [dict(row) for row in rows], "total_segments": total}
