"""Payment transactions for the ISP console.

A callback is evidence, not a payment. Verification asks the provider and
manual confirmation is an explicit, audited operator action.

Specification: Chapter 11 §11.3, §11.6.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant
from nou.core.errors import ErrorCode, NouError
from nou.core.security.jwt import SessionClaims
from nou.services.payment import verification

ISP_STAFF = require_roles("isp_owner", "isp_admin", "isp_staff")
ISP_ADMIN = require_roles("isp_owner", "isp_admin")
router = APIRouter(prefix="/transactions", tags=["isp"])


class ManualConfirm(BaseModel):
    reference: str = Field(min_length=3, max_length=120)


@router.get("")
async def list_transactions(
    status: str | None = Query(default=None),
    subscriber_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(50, ge=1, le=200),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT p.id, p.subscriber_id, s.msisdn, p.amount_minor, p.status, "
                "p.provider, p.provider_txn_id, p.initiated_at, p.verified_at, "
                "p.failure_reason FROM payment_transactions p "
                "JOIN subscribers s ON s.id = p.subscriber_id "
                "WHERE (:status IS NULL OR p.status = :status) "
                "AND (:subscriber IS NULL OR p.subscriber_id = :subscriber) "
                "ORDER BY p.created_at DESC LIMIT :limit"
            ),
            {
                "status": status,
                "subscriber": str(subscriber_id) if subscriber_id else None,
                "limit": limit,
            },
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.get("/{payment_id}")
async def transaction_detail(
    payment_id: uuid.UUID,
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    row = (
        await context.session.execute(
            text(
                "SELECT p.*, s.msisdn, s.name AS subscriber_name "
                "FROM payment_transactions p JOIN subscribers s ON s.id = p.subscriber_id "
                "WHERE p.id = :id"
            ),
            {"id": str(payment_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Transaction not found.")
    return dict(row)


@router.post("/{payment_id}/verify")
async def verify_transaction(
    payment_id: uuid.UUID,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_STAFF),
) -> dict[str, object]:
    payment = (
        await context.session.execute(
            text("SELECT * FROM payment_transactions WHERE id = :id"),
            {"id": str(payment_id)},
        )
    ).mappings().first()
    if payment is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Transaction not found.")
    status = await verification.verify_one(
        context.session, tenant_id=context.tenant.id, payment=dict(payment)
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="payment.verified",
        entity_type="payment",
        entity_id=str(payment_id),
        after={"outcome": status},
    )
    return {"id": str(payment_id), "outcome": status}


@router.post("/{payment_id}/confirm")
async def confirm_transaction(
    payment_id: uuid.UUID,
    payload: ManualConfirm,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    try:
        result = await verification.confirm_manually(
            context.session,
            tenant_id=context.tenant.id,
            payment_id=payment_id,
            reference=payload.reference,
            verified_by=uuid.UUID(principal.subject)
            if principal.role != "api_key"
            else None,
        )
    except LookupError as exc:
        raise NouError(ErrorCode.NOT_FOUND, detail="Transaction not found.") from exc
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="payment.confirmed_manually",
        entity_type="payment",
        entity_id=str(payment_id),
        after={"reference": payload.reference},
    )
    return result


@router.post("/verify-pending")
async def verify_pending(
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_STAFF),
) -> dict[str, Any]:
    return await verification.verify_pending(
        context.session, tenant_id=context.tenant.id
    )
