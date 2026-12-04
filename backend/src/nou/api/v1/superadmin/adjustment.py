"""Credits and write-offs against platform invoices.

An adjustment is a signed amount and is always attributable to the staff member
who applied it.

Specification: Chapter 4 §4.7.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from nou.api.deps.auth import require_roles
from nou.api.v1._common import audit_platform
from nou.core.database import get_session_factory
from nou.core.security.jwt import SessionClaims
from nou.services.tenant import adjustment as adjustment_service

NOU_WRITE = require_roles("nou_admin", "nou_superadmin")
router = APIRouter(tags=["superadmin"])


class AdjustmentCreate(BaseModel):
    tenant_id: uuid.UUID
    invoice_id: uuid.UUID
    amount_minor: int = Field(description="Signed minor units; negative is a credit.")
    reason: str = Field(min_length=4, max_length=500)


@router.get("/adjustments")
async def list_adjustments(
    tenant_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(100, ge=1, le=500),
) -> dict[str, object]:
    async with get_session_factory()() as session:
        rows = await adjustment_service.list_adjustments(
            session, tenant_id=tenant_id, limit=limit
        )
    return {"items": rows}


@router.post("/adjustments", status_code=201)
async def create_adjustment(
    payload: AdjustmentCreate,
    principal: SessionClaims = Depends(NOU_WRITE),
) -> dict[str, object]:
    async with get_session_factory()() as session:  # noqa: SIM117
        async with session.begin():
            result = await adjustment_service.create(
                session,
                tenant_id=payload.tenant_id,
                invoice_id=payload.invoice_id,
                amount_minor=payload.amount_minor,
                reason=payload.reason,
                created_by=uuid.UUID(principal.subject),
            )
            await audit_platform(
                session,
                actor_id=principal.subject,
                action="adjustment.created",
                tenant_id=payload.tenant_id,
                entity_type="adjustment",
                entity_id=str(result["id"]),
                after={
                    "invoice_id": str(payload.invoice_id),
                    "amount_minor": payload.amount_minor,
                    "reason": payload.reason,
                },
            )
    return result
