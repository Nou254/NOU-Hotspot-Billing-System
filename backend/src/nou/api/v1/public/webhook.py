"""Developer webhooks for the ISP public API.

A webhook is an outbound delivery record; the worker retries it. Management is
available to an ISP admin session or an API key holding ``webhooks:manage``.

Specification: Chapter 22 §22.4.6, Chapter 21 §21.7.
"""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import text

from nou.api.deps.auth import get_principal
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.core.database import get_session_factory
from nou.core.errors import ErrorCode, NouError
from nou.core.security.api_keys import has_scope
from nou.core.security.jwt import SessionClaims

router = APIRouter(prefix="/public", tags=["public"])


async def webhook_manager(
    request: Request, principal: SessionClaims = Depends(get_principal)
) -> SessionClaims:
    if principal.role in {"isp_owner", "isp_admin"}:
        return principal
    scopes = tuple(getattr(request.state, "api_key_scopes", ()) or ())
    if scopes and has_scope(scopes, "webhooks:manage"):
        return principal
    raise NouError(ErrorCode.FORBIDDEN)


class WebhookTest(BaseModel):
    url: HttpUrl
    event: str = Field(default="webhook.test", max_length=80)
    payload: dict[str, object] = Field(default_factory=dict)


@router.get("/webhooks/deliveries")
async def list_deliveries(
    status: str | None = Query(default=None),
    limit: int = Query(50, ge=1, le=200),
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(webhook_manager),
) -> dict[str, object]:
    async with get_session_factory()() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT id, event, url, status, attempts, response_code, last_error, "
                    "next_attempt_at, created_at FROM public.webhook_deliveries "
                    "WHERE tenant_id = :tenant AND (:status IS NULL OR status = :status) "
                    "ORDER BY created_at DESC LIMIT :limit"
                ),
                {
                    "tenant": str(context.tenant.id),
                    "status": status,
                    "limit": limit,
                },
            )
        ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.post("/webhooks/test", status_code=201)
async def enqueue_test(
    payload: WebhookTest,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(webhook_manager),
) -> dict[str, object]:
    delivery_id = uuid.uuid4()
    async with get_session_factory()() as session:
        await session.execute(
            text(
                "INSERT INTO public.webhook_deliveries "
                "(id, tenant_id, event, url, payload, status, attempts, next_attempt_at, "
                "created_at, updated_at) "
                "VALUES (:id, :tenant, :event, :url, CAST(:payload AS jsonb), 'pending', 0, "
                "now(), now(), now())"
            ),
            {
                "id": str(delivery_id),
                "tenant": str(context.tenant.id),
                "event": payload.event,
                "url": str(payload.url),
                "payload": json.dumps(payload.payload),
            },
        )
        await session.commit()
    return {"id": str(delivery_id), "status": "pending"}
