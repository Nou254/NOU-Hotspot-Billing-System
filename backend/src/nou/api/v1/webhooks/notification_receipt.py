"""Provider delivery receipts for SMS.

A receipt only moves a delivery forward. The caller must sign the raw body so a
third party cannot mark messages delivered or failed at will.

Specification: Chapter 13 §13.5, Chapter 23 §23.8.
"""

from __future__ import annotations

import hashlib
import hmac
import json

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.config import get_settings
from nou.core.errors import ErrorCode, NouError
from nou.services.notification import receipt

router = APIRouter(prefix="/webhooks", tags=["webhooks"])
_TERMINAL = {"delivered", "failed", "rejected", "expired"}


class ReceiptPayload(BaseModel):
    provider_message_id: str = Field(min_length=1, max_length=120)
    status: str = Field(min_length=3, max_length=20)
    reason: str | None = Field(default=None, max_length=255)


@router.post("/notification/receipt")
async def notification_receipt(
    request: Request,
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    body = await request.body()
    settings = get_settings()
    secret = settings.agent_shared_secret or settings.enrollment_hmac_key
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    supplied = request.headers.get("X-Receipt-Signature", "").lower()
    if not supplied or not hmac.compare_digest(expected, supplied):
        raise NouError(ErrorCode.UNAUTHENTICATED, detail="Invalid receipt signature.")
    try:
        payload = ReceiptPayload.model_validate(json.loads(body))
    except (json.JSONDecodeError, ValueError) as exc:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="Malformed receipt.") from exc
    if payload.status not in _TERMINAL:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="Unknown receipt status.")
    return await receipt.apply(
        context.session,
        provider_message_id=payload.provider_message_id,
        status=payload.status,
        reason=payload.reason,
    )
