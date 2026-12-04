"""ISP admin API used by the 38 isp-admin screens."""


from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.services import lifecycle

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


@router.get("/at-risk")


async def at_risk(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    return {"items": await lifecycle.at_risk(context.session, days=7)}


@router.post("/at-risk/remind")


async def remind(context: TenantContext = Depends(tenant_context)) -> dict[str, int]:
    sent = await lifecycle.send_due_reminders(context.session, tenant_id=context.tenant.id)
    return {"sent": sent}
