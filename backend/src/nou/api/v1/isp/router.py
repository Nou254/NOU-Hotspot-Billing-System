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


@router.get("/routers")


async def routers(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT r.id, r.name, r.serial_number, r.status, r.firmware_version, "
                "r.last_seen_at, s.name AS site_name FROM routers r "
                "LEFT JOIN sites s ON s.id = r.site_id ORDER BY r.name"
            )
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}
