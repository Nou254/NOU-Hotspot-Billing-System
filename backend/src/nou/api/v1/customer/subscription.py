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



@router.get("/subscription")


async def subscription(
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    row = (
        await context.session.execute(
            text(
                """
                SELECT s.id, s.state, s.current_period_start, s.current_period_end,
                       s.grace_ends_at, s.auto_renew, p.name AS package_name,
                       v.price_minor, v.speed_down_kbps, v.device_limit
                  FROM subscriptions s
                  JOIN package_versions v ON v.id = s.package_version_id
                  JOIN packages p ON p.id = v.package_id
                 WHERE s.subscriber_id = :id
                 ORDER BY s.created_at DESC LIMIT 1
                """
            ),
            {"id": principal.subject},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="No subscription yet.")
    return dict(row)
