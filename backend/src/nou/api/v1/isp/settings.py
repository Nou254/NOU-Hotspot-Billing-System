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


@router.get("/settings")


async def settings(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text("SELECT key, value, updated_at FROM tenant_settings ORDER BY key")
        )
    ).mappings().all()
    return {"items": {row["key"]: row["value"] for row in rows}}


@router.put("/settings")


async def update_setting(
    payload: SettingUpdate, context: TenantContext = Depends(tenant_context)
) -> dict[str, object]:
    import json

    await context.session.execute(
        text(
            "INSERT INTO tenant_settings (id, key, value, updated_by, created_at, updated_at) "
            "VALUES (:id, :key, CAST(:value AS jsonb), 'api', now(), now()) "
            "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_at = now()"
        ),
        {
            "id": str(uuid.uuid4()),
            "key": payload.key,
            "value": json.dumps(payload.value),
        },
    )
    return {"key": payload.key, "value": payload.value}
