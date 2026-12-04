"""Payment channels: the accounts that collect subscriber money.

Only a verified channel can take money. Credentials are encrypted per tenant and
never returned by the API.

Specification: Chapter 11 §11.2.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant
from nou.core.security.jwt import SessionClaims
from nou.services.payment import channel_verification

ISP_ADMIN = require_roles("isp_owner", "isp_admin")
router = APIRouter(prefix="/payment-channels", tags=["isp"])


class ChannelCreate(BaseModel):
    kind: str = Field(max_length=32)
    display_name: str = Field(min_length=2, max_length=120)
    shortcode: str | None = Field(default=None, max_length=20)
    credentials: dict[str, Any] = Field(default_factory=dict)
    is_default: bool = False


class ChannelVerify(BaseModel):
    verified: bool = True
    note: str | None = Field(default=None, max_length=255)


@router.get("")
async def list_channels(
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    return {"items": await channel_verification.list_channels(context.session)}


@router.post("", status_code=201)
async def create_channel(
    payload: ChannelCreate,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    result = await channel_verification.create_channel(
        context.session,
        tenant_id=context.tenant.id,
        kind=payload.kind,
        display_name=payload.display_name,
        shortcode=payload.shortcode,
        credentials=payload.credentials,
        is_default=payload.is_default,
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="payment_channel.created",
        entity_type="payment_channel",
        entity_id=str(result["id"]),
        after={"kind": payload.kind, "display_name": payload.display_name},
    )
    return result


@router.post("/{channel_id}/verify")
async def verify_channel(
    channel_id: uuid.UUID,
    payload: ChannelVerify,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    result = await channel_verification.set_verification(
        context.session,
        channel_id=channel_id,
        verified=payload.verified,
        verified_by=uuid.UUID(principal.subject) if principal.role != "api_key" else None,
        note=payload.note,
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="payment_channel.verified",
        entity_type="payment_channel",
        entity_id=str(channel_id),
        after={"verified": payload.verified},
    )
    return result


@router.post("/{channel_id}/default")
async def make_default(
    channel_id: uuid.UUID,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    await channel_verification.make_default(context.session, channel_id)
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="payment_channel.default_changed",
        entity_type="payment_channel",
        entity_id=str(channel_id),
    )
    return {"id": str(channel_id), "is_default": True}
