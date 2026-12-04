"""Refunds against settled subscriber payments.

Requesting and approving are separate roles: support staff can ask, an owner or
admin must approve, and processing is irreversible.

Specification: Chapter 11 §11.9.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant
from nou.core.security.jwt import SessionClaims
from nou.services.payment import refund as refund_service

ISP_STAFF = require_roles("isp_owner", "isp_admin", "isp_staff")
ISP_ADMIN = require_roles("isp_owner", "isp_admin")
router = APIRouter(tags=["isp"])


class RefundCreate(BaseModel):
    payment_id: uuid.UUID
    amount_minor: int = Field(gt=0)
    reason: str = Field(min_length=4, max_length=1000)


@router.get("/refunds")
async def list_refunds(
    limit: int = Query(50, ge=1, le=200),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    return {"items": await refund_service.list_refunds(context.session, limit=limit)}


@router.post("/refunds", status_code=201)
async def request_refund(
    payload: RefundCreate,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_STAFF),
) -> dict[str, object]:
    result = await refund_service.request(
        context.session,
        payment_id=payload.payment_id,
        amount_minor=payload.amount_minor,
        reason=payload.reason,
        requested_by=principal.subject,  # type: ignore[arg-type]
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="refund.requested",
        entity_type="refund_request",
        entity_id=str(result["id"]),
        after={"payment_id": str(payload.payment_id), "amount_minor": payload.amount_minor},
    )
    return result


@router.post("/refunds/{refund_id}/approve")
async def approve_refund(
    refund_id: uuid.UUID,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    result = await refund_service.approve(
        context.session, refund_id=refund_id, approved_by=principal.subject  # type: ignore[arg-type]
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="refund.approved",
        entity_type="refund_request",
        entity_id=str(refund_id),
    )
    return result


@router.post("/refunds/{refund_id}/process")
async def process_refund(
    refund_id: uuid.UUID,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    result = await refund_service.process(context.session, refund_id=refund_id)
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="refund.processed",
        entity_type="refund_request",
        entity_id=str(refund_id),
        after=result,
    )
    return result
