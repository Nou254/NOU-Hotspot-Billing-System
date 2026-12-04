"""Router agent sync, the one write path routers use.

The agent proves possession of the shared enrolment secret with an HMAC over the
raw body. One round trip returns heartbeat acknowledgement, applied command
acks and the work that is due, so a flaky tunnel does not need three requests.

Specification: Chapter 7 §7.6, Chapter 12 §12.5.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.config import get_settings
from nou.core.errors import ErrorCode, NouError
from nou.services.network import agent_protocol

router = APIRouter(prefix="/webhooks/agent", tags=["webhooks"])


class Ack(BaseModel):
    command_id: uuid.UUID
    applied: bool = True
    detail: str | None = None


class AgentSync(BaseModel):
    router_id: uuid.UUID
    protocol_version: str | None = Field(default=None, max_length=16)
    firmware_version: str | None = Field(default=None, max_length=40)
    health: dict[str, object] | None = None
    acknowledgements: list[Ack] = Field(default_factory=list)


def _verify(signature: str, body: bytes) -> None:
    settings = get_settings()
    secret = settings.agent_shared_secret or settings.enrollment_hmac_key
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if not signature or not hmac.compare_digest(expected, signature.lower()):
        raise NouError(ErrorCode.UNAUTHENTICATED, detail="Invalid agent signature.")


@router.post("/sync")
async def sync(
    request: Request,
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    body = await request.body()
    _verify(request.headers.get("X-Agent-Signature", ""), body)
    try:
        payload = AgentSync.model_validate(json.loads(body))
    except (json.JSONDecodeError, ValueError) as exc:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="Malformed agent payload.") from exc
    agent_protocol.require_protocol(payload.protocol_version)
    return await agent_protocol.sync(
        context.session,
        tenant_id=context.tenant.id,
        router_id=payload.router_id,
        firmware_version=payload.firmware_version,
        health=payload.health,
        acknowledgements=[ack.model_dump() for ack in payload.acknowledgements],
    )
