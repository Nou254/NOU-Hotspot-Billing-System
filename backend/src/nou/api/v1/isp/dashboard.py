"""ISP admin API used by the 38 isp-admin screens."""


from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context

ISP_STAFF = require_roles("isp_owner", "isp_admin", "isp_staff")


class SubscriberCreate(BaseModel):
    msisdn: str
    name: str | None = None
    email: str | None = None
    zone_id: uuid.UUID | None = None


class SubscriberUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    status: str | None = Field(default=None, pattern="^(pending|active|suspended|terminated)$")
    notes: str | None = None


class SettingUpdate(BaseModel):
    key: str
    value: dict[str, object]


router = APIRouter()


@router.get("/dashboard")


async def dashboard(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    counts = (
        await context.session.execute(
            text(
                "SELECT state, COUNT(*) AS count FROM subscriptions GROUP BY state"
            )
        )
    ).mappings().all()
    by_state = {row["state"]: int(row["count"]) for row in counts}
    revenue = (
        await context.session.execute(
            text(
                "SELECT COALESCE(SUM(amount_minor), 0) FROM payment_transactions "
                "WHERE status='succeeded' AND verified_at >= date_trunc('month', now())"
            )
        )
    ).scalar_one()
    routers = (
        await context.session.execute(
            text("SELECT status, COUNT(*) FROM routers GROUP BY status")
        )
    ).mappings().all()
    return {
        "tenant": context.tenant.subdomain,
        "subscriptions": {
            "active": by_state.get("active", 0),
            "grace": by_state.get("grace", 0),
            "suspended": by_state.get("suspended", 0),
            "pending": by_state.get("pending_payment", 0),
            "ended": by_state.get("ended", 0),
        },
        "revenue_this_month_minor": int(revenue),
        "routers": {row["status"]: int(row["count"]) for row in routers},
        "open_discrepancies": (
            await context.session.execute(
                text("SELECT COUNT(*) FROM reconciliation_discrepancies WHERE status='open'")
            )
        ).scalar_one(),
    }
