"""Subscriber notification preferences and history.

Preferences are per channel; the delivery history is scoped to the session's
subscriber. A subscriber can always turn off marketing messages.

Specification: Chapter 13 §13.2, Chapter 18 §18.6.
"""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import text

from nou.api.deps.auth import get_principal
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import subscriber_id
from nou.core.security.jwt import SessionClaims

router = APIRouter(prefix="/customer", tags=["customer"])


class PreferenceUpdate(BaseModel):
    channel: str = "sms"
    enabled: bool = True
    quiet_hours: dict[str, object] | None = None


@router.get("/notification-preferences")
async def get_preferences(
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT channel, enabled, quiet_hours, updated_at "
                "FROM notification_preferences WHERE subscriber_id = :id"
            ),
            {"id": str(subscriber_id(principal))},
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.put("/notification-preferences")
async def update_preference(
    payload: PreferenceUpdate,
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    subject = subscriber_id(principal)
    await context.session.execute(
        text(
            "INSERT INTO notification_preferences "
            "(id, subscriber_id, channel, enabled, quiet_hours, created_at, updated_at) "
            "VALUES (:id, :sub, :channel, :enabled, CAST(:quiet AS jsonb), now(), now()) "
            "ON CONFLICT (subscriber_id, channel) DO UPDATE SET enabled = EXCLUDED.enabled, "
            "quiet_hours = EXCLUDED.quiet_hours, updated_at = now()"
        ),
        {
            "id": str(uuid.uuid4()),
            "sub": str(subject),
            "channel": payload.channel,
            "enabled": payload.enabled,
            "quiet": json.dumps(payload.quiet_hours or {}),
        },
    )
    if payload.channel == "sms":
        await context.session.execute(
            text(
                "UPDATE subscribers SET marketing_opt_in = :enabled, updated_at = now() "
                "WHERE id = :id"
            ),
            {"id": str(subject), "enabled": payload.enabled},
        )
    return {"channel": payload.channel, "enabled": payload.enabled}


@router.get("/notifications")
async def notification_history(
    limit: int = Query(20, ge=1, le=100),
    principal: SessionClaims = Depends(get_principal),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT id, channel, template_key, subject, body, status, sent_at, created_at "
                "FROM notification_deliveries WHERE subscriber_id = :id "
                "ORDER BY created_at DESC LIMIT :limit"
            ),
            {"id": str(subscriber_id(principal)), "limit": limit},
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}
