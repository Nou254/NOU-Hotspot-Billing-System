"""Subscriber profile and phone-number change.

Changing the login number requires proving possession of the new number with an
OTP and that the number is not already registered. The old number is replaced
only after both checks pass.

Specification: Chapter 18 §18.3, Chapter 23 §23.5.2.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import text

from nou.api.deps.auth import get_principal
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant, subscriber_id, subscriber_row
from nou.core.errors import ErrorCode, NouError
from nou.core.redis import get_redis
from nou.core.security.jwt import SessionClaims
from nou.core.security.otp import OtpResult, verify_otp
from nou.services import auth as auth_service
from nou.utils.phone import PhoneError, normalise_phone

router = APIRouter(prefix="/customer", tags=["customer"])


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    email: EmailStr | None = None
    marketing_opt_in: bool | None = None


class PhoneChangeRequest(BaseModel):
    new_phone: str = Field(min_length=7, max_length=20)


class PhoneChangeVerify(PhoneChangeRequest):
    code: str = Field(min_length=4, max_length=8)


@router.get("/profile")
async def get_profile(
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    row = await subscriber_row(context.session, subscriber_id(principal))
    return {
        key: row[key]
        for key in ("id", "msisdn", "name", "email", "status", "marketing_opt_in", "created_at")
    }


@router.patch("/profile")
async def update_profile(
    payload: ProfileUpdate,
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    subject = subscriber_id(principal)
    values = payload.model_dump(exclude_none=True)
    if not values:
        return {"updated": False}
    if "email" in values:
        values["email"] = str(values["email"])
    assignments = ", ".join(f"{key} = :{key}" for key in values)
    # ``assignments`` is built only from this request model's field names.
    await context.session.execute(
        text(
            f"UPDATE subscribers SET {assignments}, updated_at = now() "  # noqa: S608
            "WHERE id = :id"),
        {**values, "id": str(subject)},
    )
    await audit_tenant(
        context.session,
        user_id=str(subject),
        action="subscriber.profile_updated",
        entity_type="subscriber",
        entity_id=str(subject),
        after={key: value for key, value in values.items() if key != "email"},
    )
    return {"updated": True, **values}


@router.post("/profile/phone-change/request")
async def request_phone_change(
    payload: PhoneChangeRequest,
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    try:
        new_phone = normalise_phone(payload.new_phone)
    except PhoneError as exc:
        raise NouError(ErrorCode.INVALID_PHONE) from exc
    existing = (
        await context.session.execute(
            text("SELECT 1 FROM subscribers WHERE msisdn = :msisdn"),
            {"msisdn": new_phone},
        )
    ).scalar_one_or_none()
    if existing:
        raise NouError(ErrorCode.ALREADY_EXISTS, detail="That number is already registered.")
    return await auth_service.request_subscriber_code(
        context.tenant.id, context.tenant.subdomain, new_phone
    )


@router.post("/profile/phone-change/verify")
async def verify_phone_change(
    payload: PhoneChangeVerify,
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    try:
        new_phone = normalise_phone(payload.new_phone)
    except PhoneError as exc:
        raise NouError(ErrorCode.INVALID_PHONE) from exc
    result = await verify_otp(
        get_redis(),
        tenant_id=context.tenant.subdomain,
        phone=new_phone,
        code=payload.code,
    )
    if result is OtpResult.EXPIRED:
        raise NouError(ErrorCode.OTP_EXPIRED)
    if result is not OtpResult.VERIFIED:
        raise NouError(ErrorCode.OTP_INVALID)
    subject = subscriber_id(principal)
    await context.session.execute(
        text("UPDATE subscribers SET msisdn = :msisdn, updated_at = now() WHERE id = :id"),
        {"id": str(subject), "msisdn": new_phone},
    )
    await audit_tenant(
        context.session,
        user_id=str(subject),
        action="subscriber.phone_changed",
        entity_type="subscriber",
        entity_id=str(subject),
        after={"msisdn": new_phone},
    )
    return {"msisdn": new_phone, "changed": True}
