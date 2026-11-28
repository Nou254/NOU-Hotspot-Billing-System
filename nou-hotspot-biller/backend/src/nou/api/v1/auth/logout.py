"""Authentication endpoints for all three audiences."""


from __future__ import annotations
from datetime import UTC, datetime
from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, EmailStr, Field
from nou.config import get_settings
from nou.services import auth as auth_service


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



@router.post("/logout", summary="Revoke the current session")


async def logout(request: Request, response: Response) -> dict[str, bool]:
    principal = getattr(request.state, "principal", None)
    if principal is not None:
        await auth_service.logout(principal.session_id)
    response.delete_cookie("nou_session")
    return {"logged_out": True}
