"""Subscriber portal API. Every endpoint is scoped to the session's subscriber."""


from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text

from nou.api.deps.auth import get_principal
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.core.errors import ErrorCode, NouError
from nou.core.security.jwt import SessionClaims

router = APIRouter(prefix="/customer", tags=["customer"])


class RenewalRequest(BaseModel):
    package_version_id: uuid.UUID
    channel_id: uuid.UUID | None = None


def _subscriber_id(principal: SessionClaims) -> uuid.UUID:
    try:
        return uuid.UUID(principal.subject)
    except ValueError as exc:
        raise NouError(ErrorCode.UNAUTHENTICATED) from exc


async def _subscriber(context: TenantContext, subscriber_id: uuid.UUID) -> Any:
    row = (
        await context.session.execute(
            text("SELECT * FROM subscribers WHERE id = :id"), {"id": str(subscriber_id)}
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Subscriber not found.")
    return row



@router.get("/payments")


async def payment_history(
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT id, amount_minor, status, provider, provider_txn_id, initiated_at, "
                "verified_at FROM payment_transactions WHERE subscriber_id = :id "
                "ORDER BY created_at DESC LIMIT 50"
            ),
            {"id": principal.subject},
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}
