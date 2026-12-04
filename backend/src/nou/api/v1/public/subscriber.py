"""Public subscriber self-service.

Registration creates a pending subscriber; no payment or provisioning happens
until a package is bought. Status lookup exposes only the connection state for a
number the caller already knows.

Specification: Chapter 18 §18.1, Chapter 20 §20.4.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import text

from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant
from nou.core.errors import ErrorCode, NouError
from nou.services.subscriber import eligibility
from nou.utils.phone import PhoneError, normalise_phone

router = APIRouter(prefix="/public", tags=["public"])


class SubscriberRegister(BaseModel):
    msisdn: str = Field(min_length=7, max_length=20)
    name: str | None = Field(default=None, min_length=2, max_length=120)
    email: EmailStr | None = None


@router.post("/subscriber/register", status_code=201)
async def register_subscriber(
    payload: SubscriberRegister,
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    try:
        msisdn = normalise_phone(payload.msisdn)
    except PhoneError as exc:
        raise NouError(ErrorCode.INVALID_PHONE) from exc
    existing = (
        await context.session.execute(
            text("SELECT id FROM subscribers WHERE msisdn = :msisdn"), {"msisdn": msisdn}
        )
    ).scalar_one_or_none()
    if existing:
        raise NouError(
            ErrorCode.ALREADY_EXISTS,
            detail="That number is already registered. Sign in from the portal.",
        )
    subscriber_id = uuid.uuid4()
    await context.session.execute(
        text(
            "INSERT INTO subscribers (id, msisdn, name, email, status, created_at, updated_at) "
            "VALUES (:id, :msisdn, :name, :email, 'pending', now(), now())"
        ),
        {
            "id": str(subscriber_id),
            "msisdn": msisdn,
            "name": payload.name,
            "email": str(payload.email) if payload.email else None,
        },
    )
    await audit_tenant(
        context.session,
        user_id=None,
        action="subscriber.self_registered",
        entity_type="subscriber",
        entity_id=str(subscriber_id),
        after={"msisdn": msisdn},
    )
    return {"id": str(subscriber_id), "status": "pending"}


@router.get("/subscriber/status")
async def subscriber_status(
    msisdn: str = Query(min_length=7, max_length=20),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    try:
        normalised = normalise_phone(msisdn)
    except PhoneError as exc:
        raise NouError(ErrorCode.INVALID_PHONE) from exc
    return await eligibility.connection_state(context.session, normalised)
