"""Authentication endpoints for all three audiences."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, EmailStr, Field

from nou.api.deps.tenant_context import require_tenant
from nou.config import get_settings
from nou.core.errors import ErrorCode, NouError
from nou.services import auth as auth_service
from nou.utils.phone import normalise_phone

router = APIRouter(prefix="/auth", tags=["auth"])


class StaffLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=200)


class NouLogin(StaffLogin):
    mfa_code: str | None = Field(default=None, min_length=6, max_length=8)


class OtpRequest(BaseModel):
    phone: str


class OtpVerify(BaseModel):
    phone: str
    code: str = Field(min_length=4, max_length=8)


def _set_session_cookie(response: Response, token: str, expires_at: datetime) -> None:
    settings = get_settings()
    response.set_cookie(
        "nou_session",
        token,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=max(1, int((expires_at - datetime.now(UTC)).total_seconds())),
    )


@router.post("/login", summary="ISP staff login")
async def staff_login(
    payload: StaffLogin, request: Request, response: Response
) -> dict[str, object]:
    tenant = await require_tenant(request)
    session = await auth_service.login_isp_staff(
        tenant.id, tenant.subdomain, payload.email, payload.password
    )
    _set_session_cookie(response, session.token, session.expires_at)
    return {
        "access_token": session.token,
        "token_type": "bearer",
        "expires_at": session.expires_at.isoformat(),
        "role": session.role,
        "tenant": tenant.subdomain,
    }


@router.post("/nou/login", summary="N.O.U. staff login")
async def nou_login(payload: NouLogin, response: Response) -> dict[str, object]:
    session = await auth_service.login_nou_staff(
        payload.email, payload.password, mfa_code=payload.mfa_code
    )
    _set_session_cookie(response, session.token, session.expires_at)
    return {
        "access_token": session.token,
        "token_type": "bearer",
        "expires_at": session.expires_at.isoformat(),
        "role": session.role,
    }


@router.get("/me", summary="The authenticated principal")
async def me(request: Request) -> dict[str, object]:
    principal = getattr(request.state, "principal", None)
    if principal is None:
        raise NouError(ErrorCode.UNAUTHENTICATED)
    return {
        "subject": principal.subject,
        "kind": principal.kind.value,
        "role": principal.role,
        "tenant": principal.tenant_id,
        "mfa_verified": principal.mfa_verified,
        "expires_at": principal.expires_at,
    }


@router.post("/logout", summary="Revoke the current session")
async def logout(request: Request, response: Response) -> dict[str, bool]:
    principal = getattr(request.state, "principal", None)
    if principal is not None:
        await auth_service.logout(principal.session_id)
    response.delete_cookie("nou_session")
    return {"logged_out": True}


@router.post("/customer/otp/request", summary="Send a subscriber login code")
async def otp_request(payload: OtpRequest, request: Request) -> dict[str, object]:
    tenant = await require_tenant(request)
    return await auth_service.request_subscriber_code(
        tenant.id, tenant.subdomain, payload.phone
    )


@router.post("/customer/otp/verify", summary="Exchange a code for a session")
async def otp_verify(
    payload: OtpVerify, request: Request, response: Response
) -> dict[str, object]:
    tenant = await require_tenant(request)
    session = await auth_service.login_subscriber(
        tenant.id, tenant.subdomain, payload.phone, payload.code
    )
    _set_session_cookie(response, session.token, session.expires_at)
    return {
        "access_token": session.token,
        "token_type": "bearer",
        "expires_at": session.expires_at.isoformat(),
        "subscriber_id": session.subject,
    }
