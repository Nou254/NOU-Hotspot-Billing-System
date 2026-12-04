"""Public (unauthenticated) endpoints: signup, catalogue, checkout.


These are the marketing site and the checkout page. They are tenant-scoped by


``?tenant=`` or ``X-Tenant-Slug``, except signup, which creates the tenant.


"""


from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import text

from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.core.errors import ErrorCode, NouError
from nou.services import payments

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



@router.post("/payment/initiate", summary="Start a checkout payment")


async def initiate(
    payload: PaymentInitiateRequest,
    request: Request,
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    callback_url = str(request.base_url).rstrip("/") + "/v1/webhooks/payment/callback"
    return await payments.initiate_payment(
        context.session,
        tenant_id=context.tenant.id,
        msisdn=payload.msisdn,
        package_version_id=payload.package_version_id,
        channel_id=payload.channel_id,
        callback_url=callback_url,
    )


@router.get("/payments/{provider_txn_id}", summary="Payment status for the checkout page")


async def payment_status(
    provider_txn_id: str, context: TenantContext = Depends(tenant_context)
) -> dict[str, object]:
    row = (
        await context.session.execute(
            text(
                "SELECT p.id, p.status, p.amount_minor, p.provider_txn_id, "
                "p.verified_at, s.state AS subscription_state, s.current_period_end "
                "FROM payment_transactions p "
                "LEFT JOIN subscriptions s ON s.id = p.subscription_id "
                "WHERE p.provider_txn_id = :txn"
            ),
            {"txn": provider_txn_id},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Unknown transaction.")
    return dict(row)
