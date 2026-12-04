"""Public (unauthenticated) endpoints: signup, catalogue, checkout.


These are the marketing site and the checkout page. They are tenant-scoped by


``?tenant=`` or ``X-Tenant-Slug``, except signup, which creates the tenant.


"""


from __future__ import annotations

import uuid

from fastapi import APIRouter
from pydantic import BaseModel, EmailStr, Field

from nou.services import onboarding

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



@router.post("/signup", status_code=201, summary="Create an ISP tenant")


async def signup(payload: SignupRequest) -> dict[str, object]:
    return await onboarding.signup_tenant(
        organisation=payload.organisation,
        subdomain=payload.subdomain,
        email=str(payload.email),
        phone=payload.phone,
        owner_name=payload.owner_name,
        password=payload.password,
        plan_code=payload.plan_code,
    )
