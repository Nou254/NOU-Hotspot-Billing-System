"""Captive portal API: everything the login page needs, unauthenticated."""


from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.services import payments

router = APIRouter(prefix="/captive", tags=["captive"])


class PaymentInitiate(BaseModel):
    msisdn: str
    package_version_id: uuid.UUID
    channel_id: uuid.UUID | None = None


class VoucherRedeem(BaseModel):
    msisdn: str
    code: str = Field(min_length=4, max_length=24)
    pin: str = Field(min_length=4, max_length=12)



@router.post("/payment/initiate", summary="Start a payment from the portal")


async def initiate(
    payload: PaymentInitiate,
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
