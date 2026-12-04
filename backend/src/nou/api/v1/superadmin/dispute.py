"""An ISP contesting a platform invoice.

An open dispute pauses enforcement for that invoice.

Specification: Chapter 4 §4.8.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from nou.api.deps.auth import require_roles
from nou.api.v1._common import audit_platform
from nou.core.database import get_session_factory
from nou.core.security.jwt import SessionClaims
from nou.services.tenant import dispute as dispute_service

NOU_WRITE = require_roles("nou_admin", "nou_superadmin")
router = APIRouter(tags=["superadmin"])


class DisputeCreate(BaseModel):
    tenant_id: uuid.UUID
    invoice_id: uuid.UUID
    reason: str = Field(min_length=4, max_length=2000)


class DisputeResolve(BaseModel):
    resolution: str = Field(min_length=4, max_length=2000)
    status: str = Field(default="resolved", pattern="^(resolved|rejected)$")


@router.get("/disputes")
async def list_disputes(
    status: str | None = Query(default=None),
    limit: int = Query(100, ge=1, le=500),
) -> dict[str, object]:
    async with get_session_factory()() as session:
        rows = await dispute_service.list_disputes(session, status=status, limit=limit)
    return {"items": rows}


@router.post("/disputes", status_code=201)
async def open_dispute(
    payload: DisputeCreate,
    principal: SessionClaims = Depends(NOU_WRITE),
) -> dict[str, object]:
    async with get_session_factory()() as session:  # noqa: SIM117
        async with session.begin():
            result = await dispute_service.open_dispute(
                session,
                invoice_id=payload.invoice_id,
                tenant_id=payload.tenant_id,
                reason=payload.reason,
                opened_by=uuid.UUID(principal.subject),
            )
            await audit_platform(
                session,
                actor_id=principal.subject,
                action="dispute.opened",
                tenant_id=payload.tenant_id,
                entity_type="invoice_dispute",
                entity_id=str(result["id"]),
                after={"invoice_id": str(payload.invoice_id)},
            )
    return result


@router.post("/disputes/{dispute_id}/resolve")
async def resolve_dispute(
    dispute_id: uuid.UUID,
    payload: DisputeResolve,
    principal: SessionClaims = Depends(NOU_WRITE),
) -> dict[str, object]:
    async with get_session_factory()() as session:  # noqa: SIM117
        async with session.begin():
            result = await dispute_service.resolve(
                session,
                dispute_id=dispute_id,
                resolution=payload.resolution,
                status=payload.status,
                resolved_by=uuid.UUID(principal.subject),
            )
            await audit_platform(
                session,
                actor_id=principal.subject,
                action="dispute.resolved",
                tenant_id=None,
                entity_type="invoice_dispute",
                entity_id=str(dispute_id),
                after={"status": payload.status},
            )
    return result
