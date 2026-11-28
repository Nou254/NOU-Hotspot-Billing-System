"""Authentication endpoints for all three audiences."""


from __future__ import annotations
from datetime import UTC, datetime
from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, EmailStr, Field
from nou.config import get_settings
from nou.core.errors import ErrorCode, NouError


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
