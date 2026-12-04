"""ISP admin API used by the 38 isp-admin screens."""


from __future__ import annotations

import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.utils.time import utc_now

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


@router.get("/health")


async def tenant_health(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    now = utc_now()
    return {
        "tenant": context.tenant.subdomain,
        "status": context.tenant.status,
        "server_time": now.isoformat(),
        "window": (now - timedelta(days=7)).isoformat(),
    }
