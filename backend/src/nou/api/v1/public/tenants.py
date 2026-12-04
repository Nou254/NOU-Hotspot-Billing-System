"""Public (unauthenticated) endpoints: signup, catalogue, checkout.


These are the marketing site and the checkout page. They are tenant-scoped by


``?tenant=`` or ``X-Tenant-Slug``, except signup, which creates the tenant.


"""


from __future__ import annotations

import uuid

from fastapi import APIRouter
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import text

from nou.core.errors import ErrorCode, NouError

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



@router.get("/tenants/{slug}/branding", summary="Public branding for a tenant host")


async def branding(slug: str) -> dict[str, object]:
    from nou.core.database import get_session_factory

    async with get_session_factory()() as session:
        row = (
            await session.execute(
                text(
                    "SELECT subdomain, name, branding FROM public.tenants "
                    "WHERE lower(subdomain)=lower(:slug)"
                ),
                {"slug": slug},
            )
        ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Tenant not found.")
    return {"subdomain": row["subdomain"], "name": row["name"], "branding": row["branding"]}
