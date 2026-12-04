"""Schemas: authentication, sessions, staff and API keys.

Three audiences authenticate here — ISP staff, N.O.U. staff and subscribers —
and their sessions are never interchangeable (Chapter 22 §22.4.3).

Specification: Chapter 22.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import EmailStr, Field

from nou.schemas.common import BaseSchema, RequestSchema, TimestampedSchema

StaffRole = Literal["isp_owner", "isp_admin", "isp_staff", "isp_readonly"]
NouRole = Literal["nou_support", "nou_billing", "nou_admin", "nou_superadmin"]


class StaffLogin(RequestSchema):
    email: EmailStr
    password: str = Field(min_length=8, max_length=200)


class NouLogin(StaffLogin):
    mfa_code: str | None = Field(default=None, min_length=6, max_length=8)


class OtpRequest(RequestSchema):
    phone: str = Field(min_length=9, max_length=20)


class OtpVerify(RequestSchema):
    phone: str = Field(min_length=9, max_length=20)
    code: str = Field(min_length=4, max_length=8)


class SessionResponse(BaseSchema):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: datetime
    role: str
    tenant: str | None = None
    subscriber_id: uuid.UUID | None = None


class PrincipalResponse(BaseSchema):
    subject: str
    kind: Literal["staff", "subscriber", "api_key"]
    role: str
    tenant: str | None = None
    mfa_verified: bool
    expires_at: datetime


class OtpSentResponse(BaseSchema):
    sent: bool = True
    expires_in_seconds: int = Field(ge=0)
    phone: str


class LogoutResponse(BaseSchema):
    logged_out: bool = True


class PasswordChange(RequestSchema):
    current_password: str = Field(min_length=8, max_length=200)
    new_password: str = Field(min_length=10, max_length=200)


class MfaEnrolment(BaseSchema):
    secret: str
    otpauth_url: str
    recovery_codes: list[str]


class MfaConfirm(RequestSchema):
    code: str = Field(min_length=6, max_length=8)


class StaffInvite(RequestSchema):
    email: EmailStr
    name: str = Field(min_length=2, max_length=120)
    role: StaffRole
    phone: str | None = None


class StaffSummary(TimestampedSchema):
    id: uuid.UUID
    email: EmailStr
    name: str
    role: str
    status: str
    last_login_at: datetime | None = None


class StaffStatusUpdate(RequestSchema):
    status: Literal["active", "suspended", "removed"]


class ApiKeyCreate(RequestSchema):
    label: str = Field(min_length=2, max_length=80)
    scopes: list[str] = Field(min_length=1, max_length=20)
    expires_in_days: int | None = Field(default=None, ge=1, le=365)


class ApiKeyIssued(BaseSchema):
    id: uuid.UUID
    label: str
    key: str
    scopes: list[str]
    expires_at: datetime | None = None


class ApiKeySummary(TimestampedSchema):
    id: uuid.UUID
    label: str
    scopes: list[str]
    last_used_at: datetime | None = None
    expires_at: datetime | None = None
    revoked_at: datetime | None = None
