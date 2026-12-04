"""TOTP multi-factor authentication for ISP staff.

Enrolment returns the shared secret and provisioning URI exactly once; the
stored value is encrypted with the tenant key. Verification requires a valid
TOTP and flips ``mfa_enrolled``. Disabling requires a current code so a stolen
session cannot silently remove the second factor.

Specification: Chapter 22 §22.4.2, Chapter 23 §23.5.3.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import get_principal
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant
from nou.config import get_settings
from nou.core.encryption import decrypt_field, encrypt_field
from nou.core.errors import ErrorCode, NouError
from nou.core.security.jwt import SessionClaims
from nou.core.security.mfa import generate_secret, provisioning_uri, verify_totp

router = APIRouter(prefix="/auth/mfa", tags=["auth"])
_PURPOSE = "staff-mfa"


class TotpCode(BaseModel):
    code: str = Field(min_length=6, max_length=8)


async def _staff_row(context: TenantContext, user_id: uuid.UUID) -> dict[str, object]:
    row = (
        await context.session.execute(
            text("SELECT id, email, mfa_secret_enc, mfa_enrolled FROM users WHERE id = :id"),
            {"id": str(user_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Staff account not found.")
    return dict(row)


def _secret_for(tenant: str, user_id: uuid.UUID, envelope: str) -> str:
    return decrypt_field(
        envelope,
        tenant_id=tenant,
        purpose=_PURPOSE,
        context=f"{tenant}:staff:{user_id}".encode(),
    )


@router.post("/enrol", summary="Start TOTP enrolment")
async def enrol(
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(get_principal),
) -> dict[str, object]:
    user = await _staff_row(context, uuid.UUID(principal.subject))
    if user["mfa_enrolled"]:
        raise NouError(ErrorCode.CONFLICT, detail="MFA is already enrolled.")
    secret = generate_secret()
    envelope = encrypt_field(
        secret,
        tenant_id=str(context.tenant.id),
        purpose=_PURPOSE,
        context=f"{context.tenant.id}:staff:{user['id']}".encode(),
    )
    await context.session.execute(
        text(
            "UPDATE users SET mfa_secret_enc = :secret, updated_at = now() WHERE id = :id"
        ),
        {"id": str(user["id"]), "secret": envelope},
    )
    return {
        "secret": secret,
        "provisioning_uri": provisioning_uri(
            secret, account=str(user["email"]), issuer=get_settings().mfa_issuer
        ),
    }


@router.post("/verify", summary="Confirm TOTP enrolment")
async def verify(
    payload: TotpCode,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(get_principal),
) -> dict[str, object]:
    user = await _staff_row(context, uuid.UUID(principal.subject))
    if not user["mfa_secret_enc"]:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="Start enrolment first.")
    secret = _secret_for(
        str(context.tenant.id), uuid.UUID(principal.subject), str(user["mfa_secret_enc"])
    )
    if not verify_totp(secret, payload.code):
        raise NouError(ErrorCode.UNAUTHENTICATED, detail="The code is not valid.")
    await context.session.execute(
        text("UPDATE users SET mfa_enrolled = true, updated_at = now() WHERE id = :id"),
        {"id": str(user["id"])},
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="staff.mfa_enrolled",
        entity_type="user",
        entity_id=str(user["id"]),
    )
    return {"enrolled": True}


@router.post("/disable", summary="Remove TOTP from the account")
async def disable(
    payload: TotpCode,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(get_principal),
) -> dict[str, object]:
    user = await _staff_row(context, uuid.UUID(principal.subject))
    if not (user["mfa_enrolled"] and user["mfa_secret_enc"]):
        raise NouError(ErrorCode.CONFLICT, detail="MFA is not enrolled.")
    secret = _secret_for(
        str(context.tenant.id), uuid.UUID(principal.subject), str(user["mfa_secret_enc"])
    )
    if not verify_totp(secret, payload.code):
        raise NouError(ErrorCode.UNAUTHENTICATED, detail="The code is not valid.")
    await context.session.execute(
        text(
            "UPDATE users SET mfa_enrolled = false, mfa_secret_enc = NULL, "
            "updated_at = now() WHERE id = :id"
        ),
        {"id": str(user["id"])},
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="staff.mfa_disabled",
        entity_type="user",
        entity_id=str(user["id"]),
    )
    return {"enrolled": False}
