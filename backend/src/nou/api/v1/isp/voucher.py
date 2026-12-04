"""Voucher batches sold by agents.

The batch creation response is the only time plaintext PINs exist; only hashes
are stored. Redemption is atomic and can happen once.

Specification: Chapter 10 §10.6.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant
from nou.core.security.jwt import SessionClaims
from nou.services.subscriber import voucher as voucher_service

ISP_WRITE = require_roles("isp_owner", "isp_admin")
ISP_STAFF = require_roles("isp_owner", "isp_admin", "isp_staff")
router = APIRouter(prefix="/vouchers", tags=["isp"])


class BatchCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    package_version_id: uuid.UUID
    quantity: int = Field(ge=1, le=5000)
    value_minor: int = Field(ge=0)
    prefix: str = Field(default="NOU", max_length=8)
    expires_in_days: int | None = Field(default=None, ge=1, le=3650)


class VoucherRedeem(BaseModel):
    msisdn: str = Field(min_length=7, max_length=20)
    code: str = Field(min_length=4, max_length=32)
    pin: str = Field(min_length=4, max_length=12)


@router.get("")
async def list_vouchers(
    batch_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(100, ge=1, le=500),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    return {
        "items": await voucher_service.list_vouchers(
            context.session, batch_id=batch_id, limit=limit
        )
    }


@router.get("/batches")
async def list_batches(
    limit: int = Query(50, ge=1, le=200),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    return {"items": await voucher_service.batches(context.session, limit=limit)}


@router.post("/batches", status_code=201)
async def create_batch(
    payload: BatchCreate,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_WRITE),
) -> dict[str, object]:
    result = await voucher_service.create_batch(
        context.session,
        package_version_id=payload.package_version_id,
        quantity=payload.quantity,
        name=payload.name,
        value_minor=payload.value_minor,
        prefix=payload.prefix,
        expires_in_days=payload.expires_in_days,
        created_by=uuid.UUID(principal.subject) if principal.role != "api_key" else None,
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="voucher_batch.created",
        entity_type="voucher_batch",
        entity_id=str(result["batch_id"]),
        after={"quantity": payload.quantity, "value_minor": payload.value_minor},
    )
    return result


@router.post("/redeem")
async def redeem_voucher(
    payload: VoucherRedeem,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_STAFF),
) -> dict[str, object]:
    result = await voucher_service.redeem(
        context.session,
        tenant_id=context.tenant.id,
        msisdn=payload.msisdn,
        code=payload.code,
        pin=payload.pin,
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="voucher.redeemed",
        entity_type="voucher",
        entity_id=payload.code,
    )
    return result
