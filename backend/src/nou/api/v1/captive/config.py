"""Captive portal API: everything the login page needs, unauthenticated."""


from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.tenant_context import TenantContext, tenant_context

router = APIRouter(prefix="/captive", tags=["captive"])


class PaymentInitiate(BaseModel):
    msisdn: str
    package_version_id: uuid.UUID
    channel_id: uuid.UUID | None = None


class VoucherRedeem(BaseModel):
    msisdn: str
    code: str = Field(min_length=4, max_length=24)
    pin: str = Field(min_length=4, max_length=12)



@router.get("/config", summary="Portal configuration and catalogue")


async def config(
    request: Request, context: TenantContext = Depends(tenant_context)
) -> dict[str, object]:
    packages = (
        await context.session.execute(
            text(
                "SELECT p.id, p.code, v.id AS version_id, p.name, v.price_minor, "
                "v.billing_period_months, v.speed_down_kbps, v.device_limit "
                "FROM packages p JOIN package_versions v ON v.id = p.current_version_id "
                "WHERE p.is_active ORDER BY v.price_minor"
            )
        )
    ).mappings().all()
    channels = (
        await context.session.execute(
            text(
                "SELECT id, kind, display_name, shortcode FROM payment_channels "
                "WHERE status = 'verified' ORDER BY is_default DESC"
            )
        )
    ).mappings().all()
    settings_row = (
        await context.session.execute(
            text("SELECT value FROM tenant_settings WHERE key = 'business'")
        )
    ).scalar_one_or_none()
    return {
        "tenant": {"subdomain": context.tenant.subdomain, "name": context.tenant.name},
        "branding": settings_row or {},
        "packages": [dict(row) for row in packages],
        "channels": [dict(row) for row in channels],
        "portal_host": request.headers.get("host"),
    }
