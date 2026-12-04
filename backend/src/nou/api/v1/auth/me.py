"""Authentication endpoints for all three audiences."""


from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel, EmailStr, Field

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
