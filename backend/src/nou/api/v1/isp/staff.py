"""Staff administration for the ISP console.

Owners and admins add or deactivate colleagues; each staff member controls their
own notification preferences.

Specification: Chapter 19 §19.3.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import text

from nou.api.deps.auth import get_principal, require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant
from nou.core.errors import ErrorCode, NouError
from nou.core.security.jwt import SessionClaims
from nou.core.security.passwords import hash_password

ISP_ADMIN = require_roles("isp_owner", "isp_admin")
router = APIRouter(prefix="/staff", tags=["isp"])
_ROLES = {"isp_owner", "isp_admin", "isp_staff", "isp_readonly"}


class StaffCreate(BaseModel):
    email: EmailStr
    name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=200)
    role: str = "isp_staff"


class StaffUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    role: str | None = None
    is_active: bool | None = None


class PreferenceUpdate(BaseModel):
    event: str = Field(min_length=2, max_length=80)
    channel: str = "email"
    enabled: bool = True


@router.get("")
async def list_staff(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT id, email, name, role, is_active, mfa_enrolled, last_login_at, "
                "created_at FROM users ORDER BY created_at"
            )
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.post("", status_code=201)
async def create_staff(
    payload: StaffCreate,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    if payload.role not in _ROLES:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="Unknown staff role.")
    exists = (
        await context.session.execute(
            text("SELECT 1 FROM users WHERE lower(email) = lower(:email)"),
            {"email": str(payload.email)},
        )
    ).scalar_one_or_none()
    if exists:
        raise NouError(ErrorCode.ALREADY_EXISTS, detail="That email already has an account.")
    user_id = uuid.uuid4()
    await context.session.execute(
        text(
            "INSERT INTO users (id, email, name, role, password_hash, is_active, "
            "mfa_enrolled, created_at, updated_at) "
            "VALUES (:id, :email, :name, :role, :hash, true, false, now(), now())"
        ),
        {
            "id": str(user_id),
            "email": str(payload.email),
            "name": payload.name,
            "role": payload.role,
            "hash": hash_password(payload.password),
        },
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="staff.created",
        entity_type="user",
        entity_id=str(user_id),
        after={"email": str(payload.email), "role": payload.role},
    )
    return {"id": str(user_id), "email": str(payload.email), "role": payload.role}


@router.patch("/{user_id}")
async def update_staff(
    user_id: uuid.UUID,
    payload: StaffUpdate,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    values = payload.model_dump(exclude_none=True)
    if "role" in values and values["role"] not in _ROLES:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="Unknown staff role.")
    if not values:
        return {"updated": False}
    assignments = ", ".join(f"{key} = :{key}" for key in values)
    # ``assignments`` is built only from this request model's field names.
    result = await context.session.execute(
        text(
            f"UPDATE users SET {assignments}, updated_at = now() "  # noqa: S608
            "WHERE id = :id"),
        {**values, "id": str(user_id)},
    )
    if not getattr(result, "rowcount", 0):
        raise NouError(ErrorCode.NOT_FOUND, detail="Staff account not found.")
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="staff.updated",
        entity_type="user",
        entity_id=str(user_id),
        after=values,
    )
    return {"id": str(user_id), **values}


@router.get("/preferences")
async def list_preferences(
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(get_principal),
) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT event, channel, enabled FROM staff_notification_preferences "
                "WHERE user_id = :id ORDER BY event"
            ),
            {"id": principal.subject},
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.put("/preferences")
async def set_preference(
    payload: PreferenceUpdate,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(get_principal),
) -> dict[str, object]:
    await context.session.execute(
        text(
            "INSERT INTO staff_notification_preferences "
            "(id, user_id, event, channel, enabled, created_at, updated_at) "
            "VALUES (:id, :user, :event, :channel, :enabled, now(), now()) "
            "ON CONFLICT (user_id, event) DO UPDATE SET channel = EXCLUDED.channel, "
            "enabled = EXCLUDED.enabled, updated_at = now()"
        ),
        {
            "id": str(uuid.uuid4()),
            "user": principal.subject,
            "event": payload.event,
            "channel": payload.channel,
            "enabled": payload.enabled,
        },
    )
    return {"event": payload.event, "enabled": payload.enabled}
