"""N.O.U. staff API: tenants, plans, invoices, revenue, enforcement."""


from __future__ import annotations

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import require_roles
from nou.core.database import get_session_factory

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
