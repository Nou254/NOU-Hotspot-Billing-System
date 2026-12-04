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


@router.get("/packages")


async def packages(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT p.id, p.code, p.name, p.is_active, v.id AS version_id, "
                "v.price_minor, v.speed_down_kbps, v.device_limit, v.grace_hours "
                "FROM packages p LEFT JOIN package_versions v ON v.id = p.current_version_id "
                "ORDER BY p.name"
            )
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}
