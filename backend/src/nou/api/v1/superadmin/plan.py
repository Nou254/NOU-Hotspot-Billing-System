"""N.O.U. staff API: tenants, plans, invoices, revenue, enforcement."""


from __future__ import annotations

import uuid

from fastapi import APIRouter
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
