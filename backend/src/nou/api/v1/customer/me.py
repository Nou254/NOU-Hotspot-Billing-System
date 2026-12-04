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



@router.get("/me")


async def me(
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    row = await _subscriber(context, _subscriber_id(principal))
    return {
        "id": str(row["id"]),
        "msisdn": row["msisdn"],
        "name": row["name"],
        "status": row["status"],
        "marketing_opt_in": row["marketing_opt_in"],
    }
