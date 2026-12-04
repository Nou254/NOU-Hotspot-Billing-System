"""Subscriber portal password access.

OTP remains the primary login. A subscriber may additionally set a portal
password; once set, it can be used instead of waiting for an SMS.

Specification: Chapter 18 §18.2, Chapter 23 §23.5.2.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import get_principal
from nou.api.deps.tenant_context import TenantContext, require_tenant, tenant_context
from nou.api.v1._common import audit_tenant
from nou.core.security.jwt import SessionClaims
from nou.core.security.passwords import hash_password
from nou.services import auth as auth_service

router = APIRouter(prefix="/auth/subscriber", tags=["auth"])


class PasswordLogin(BaseModel):
    phone: str = Field(min_length=7, max_length=20)
    password: str = Field(min_length=8, max_length=200)


class PasswordSet(BaseModel):
    password: str = Field(min_length=8, max_length=200)


@router.post("/login", summary="Password login for a portal account")
async def password_login(payload: PasswordLogin, request: Request) -> dict[str, object]:
    tenant = await require_tenant(request)
    session = await auth_service.login_subscriber_password(
        tenant.id, tenant.subdomain, payload.phone, payload.password
    )
    return {
        "access_token": session.token,
        "token_type": "bearer",
        "expires_at": session.expires_at.isoformat(),
        "subscriber_id": session.subject,
    }


@router.post("/password", summary="Set or replace the portal password")
async def set_password(
    payload: PasswordSet,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(get_principal),
) -> dict[str, object]:
    await context.session.execute(
        text(
            "UPDATE subscribers SET portal_password_hash = :hash, updated_at = now() "
            "WHERE id = :id"
        ),
        {"id": principal.subject, "hash": hash_password(payload.password)},
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="subscriber.password_set",
        entity_type="subscriber",
        entity_id=principal.subject,
    )
    return {"password_set": True}
