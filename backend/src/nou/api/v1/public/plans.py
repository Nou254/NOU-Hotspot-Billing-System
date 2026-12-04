"""Public (unauthenticated) endpoints: signup, catalogue, checkout.


These are the marketing site and the checkout page. They are tenant-scoped by


``?tenant=`` or ``X-Tenant-Slug``, except signup, which creates the tenant.


"""


from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import text

from nou.api.deps.tenant_context import TenantContext, tenant_context

router = APIRouter(prefix="/public", tags=["public"])


class SignupRequest(BaseModel):
    organisation: str = Field(min_length=2, max_length=120)
    subdomain: str = Field(min_length=3, max_length=31)
    email: EmailStr
    phone: str
    owner_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=200)
    plan_code: str = "starter"


class PaymentInitiateRequest(BaseModel):
    msisdn: str
    package_version_id: uuid.UUID
    channel_id: uuid.UUID | None = None



@router.get("/plans", summary="Plans available to a tenant")


async def plans(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                """
                SELECT p.id, p.code, p.name, p.description, v.id AS version_id,
                       v.price_minor, v.billing_period_months, v.speed_down_kbps,
                       v.speed_up_kbps, v.device_limit, v.data_cap_mb
                  FROM packages p
                  JOIN package_versions v ON v.id = p.current_version_id
                 WHERE p.is_active
                 ORDER BY v.price_minor
                """
            )
        )
    ).mappings().all()
    return {"tenant": context.tenant.subdomain, "items": [dict(row) for row in rows]}
