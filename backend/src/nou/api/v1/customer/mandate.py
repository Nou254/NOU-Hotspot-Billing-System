"""Standing payment mandates for a subscriber.

Only a masked account is ever returned. A mandate is scoped to the session's
subscriber so one portal user cannot cancel another's authorisation.

Specification: Chapter 11 §11.8.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text

from nou.api.deps.auth import get_principal
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant, subscriber_id
from nou.core.security.jwt import SessionClaims
from nou.services.payment import mandate as mandate_service

router = APIRouter(prefix="/customer", tags=["customer"])


class MandateCreate(BaseModel):
    channel_id: uuid.UUID
    msisdn: str | None = None


@router.get("/mandates")
async def mandates(
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    return {
        "items": await mandate_service.for_subscriber(
            context.session, subscriber_id(principal)
        )
    }


@router.post("/mandates", status_code=201)
async def create_mandate(
    payload: MandateCreate,
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    subject = subscriber_id(principal)
    msisdn = payload.msisdn
    if msisdn is None:
        msisdn = str(
            (
                await context.session.execute(
                    text("SELECT msisdn FROM subscribers WHERE id = :id"),
                    {"id": str(subject)},
                )
            ).scalar_one()
        )
    result = await mandate_service.create(
        context.session,
        subscriber_id=subject,
        channel_id=payload.channel_id,
        msisdn=msisdn,
    )
    await audit_tenant(
        context.session,
        user_id=str(subject),
        action="mandate.created",
        entity_type="payment_mandate",
        entity_id=str(result["id"]),
        after={"channel_id": str(payload.channel_id)},
    )
    return result


@router.delete("/mandates/{mandate_id}")
async def cancel_mandate(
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
        from nou.core.errors import ErrorCode, NouError

        raise NouError(ErrorCode.NOT_FOUND, detail="Mandate not found.")
    result = await mandate_service.cancel(context.session, mandate_id=mandate_id)
    await audit_tenant(
        context.session,
        user_id=str(subject),
        action="mandate.cancelled",
        entity_type="payment_mandate",
        entity_id=str(mandate_id),
    )
    return result
