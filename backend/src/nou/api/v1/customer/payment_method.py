"""Payment methods shown in the subscriber portal.

A method is a verified tenant payment channel plus the subscriber's active
mandate against it, so the portal never offers a channel that cannot collect.

Specification: Chapter 11 §11.2, §11.8.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text

from nou.api.deps.auth import get_principal
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import subscriber_id
from nou.core.errors import ErrorCode, NouError
from nou.core.security.jwt import SessionClaims
from nou.services.payment import channel_verification
from nou.services.payment import mandate as mandate_service

router = APIRouter(prefix="/customer", tags=["customer"])


class PaymentMethodCreate(BaseModel):
    channel_id: uuid.UUID
    msisdn: str | None = None


@router.get("/payment-methods")
async def list_payment_methods(
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    subject = subscriber_id(principal)
    channels = await channel_verification.list_channels(context.session, only_verified=True)
    mandates = await mandate_service.for_subscriber(context.session, subject)
    active = {str(row["channel_id"]): row for row in mandates if row["status"] == "active"}
    items = [
        {
            **channel,
            "mandate_id": active.get(str(channel["id"]), {}).get("id"),
            "masked_account": active.get(str(channel["id"]), {}).get("masked_account"),
        }
        for channel in channels
    ]
    return {"items": items}


@router.post("/payment-methods", status_code=201)
async def authorise_payment_method(
    payload: PaymentMethodCreate,
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    subject = subscriber_id(principal)
    channel = (
        await context.session.execute(
            text("SELECT id, status FROM payment_channels WHERE id = :id"),
            {"id": str(payload.channel_id)},
        )
    ).mappings().first()
    if channel is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Payment channel not found.")
    if channel["status"] != "verified":
        raise NouError(ErrorCode.PAYMENT_CHANNEL_UNVERIFIED)
    msisdn = payload.msisdn or str(
        (
            await context.session.execute(
                text("SELECT msisdn FROM subscribers WHERE id = :id"),
                {"id": str(subject)},
            )
        ).scalar_one()
    )
    return await mandate_service.create(
        context.session,
        subscriber_id=subject,
        channel_id=payload.channel_id,
        msisdn=msisdn,
    )


@router.delete("/payment-methods/{mandate_id}")
async def remove_payment_method(
    mandate_id: uuid.UUID,
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    subject = subscriber_id(principal)
    owner = (
        await context.session.execute(
            text("SELECT subscriber_id FROM payment_mandates WHERE id = :id"),
            {"id": str(mandate_id)},
        )
    ).scalar_one_or_none()
    if owner is None or str(owner) != str(subject):
        raise NouError(ErrorCode.NOT_FOUND, detail="Payment method not found.")
    return await mandate_service.cancel(context.session, mandate_id=mandate_id)
