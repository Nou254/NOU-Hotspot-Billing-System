"""Subscriber support requests.

A ticket is an auditable, append-only record: the customer's message, the
subscriber it came from and a reference the ISP can quote. It deliberately does
not need a new table.

Specification: Chapter 18 §18.7.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import get_principal
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant, subscriber_id
from nou.core.security.jwt import SessionClaims

router = APIRouter(prefix="/customer", tags=["customer"])


class SupportRequest(BaseModel):
    subject: str = Field(min_length=3, max_length=120)
    message: str = Field(min_length=5, max_length=4000)
    category: str = Field(default="general", max_length=40)


@router.post("/support", status_code=201)
async def create_support_request(
    payload: SupportRequest,
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    subject = subscriber_id(principal)
    ticket_id = uuid.uuid4()
    await audit_tenant(
        context.session,
        user_id=str(subject),
        action="support.request",
        entity_type="support_ticket",
        entity_id=str(ticket_id),
        after={
            "subject": payload.subject,
            "message": payload.message,
            "category": payload.category,
        },
    )
    return {"ticket_id": str(ticket_id), "status": "open"}


@router.get("/support")
async def list_support_requests(
    limit: int = Query(20, ge=1, le=100),
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT id, after, created_at FROM user_audit_log "
                "WHERE action = 'support.request' AND user_id = :id "
                "ORDER BY created_at DESC LIMIT :limit"
            ),
            {"id": str(subscriber_id(principal)), "limit": limit},
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}
