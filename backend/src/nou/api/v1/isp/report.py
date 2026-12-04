"""ISP admin API used by the 38 isp-admin screens."""


from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.services import reporting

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


@router.get("/report/revenue")


async def revenue(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    start, end = reporting.period_bounds()
    return await reporting.revenue_summary(context.session, period_start=start, period_end=end)


@router.get("/report/trend")


async def trend(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    return {"items": await reporting.monthly_trend(context.session, months=6)}
