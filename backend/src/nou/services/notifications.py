"""Notification delivery with a durable outbox row per message.

A failed SMS never fails a payment: the delivery row is written in the
business transaction, the provider call happens after it, and a failure only
marks the row ``failed`` for the worker to retry.
"""

from __future__ import annotations

import os
import uuid
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.adapters.notification import (
    NotificationChannel,
    NotificationMessage,
    build_notification_adapter,
)
from nou.utils.time import utc_now

_adapter = None


def _get_adapter():  # type: ignore[no-untyped-def]
    global _adapter
    if _adapter is None:
        _adapter = build_notification_adapter()
    return _adapter


async def _mirror_to_mock_inbox(payload: dict[str, Any]) -> None:
    """Best-effort mirror so the mock SMS dashboard shows real messages."""
    base = os.environ.get("MOCK_SMS_URL")
    if not base:
        return
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            await client.post(f"{base.rstrip('/')}/inbox", json=payload)
    except Exception:  # pragma: no cover - the mock is never on the money path
        return


async def send_sms(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    recipient: str,
    body: str,
    subscriber_id: uuid.UUID | None = None,
    template_key: str | None = None,
) -> uuid.UUID:
    """Record and send one SMS. Returns the delivery id."""
    delivery_id = uuid.uuid4()
    await session.execute(
        text(
            """
            INSERT INTO notification_deliveries
              (id, subscriber_id, channel, template_key, recipient, subject, body,
               status, created_at, updated_at)
            VALUES (:id, :subscriber_id, 'sms', :template_key, :recipient, NULL,
                    :body, 'queued', now(), now())
            """
        ),
        {
            "id": str(delivery_id),
            "subscriber_id": str(subscriber_id) if subscriber_id else None,
            "template_key": template_key,
            "recipient": recipient,
            "body": body,
        },
    )
    try:
        result = await _get_adapter().send(
            NotificationMessage(
                channel=NotificationChannel.SMS,
                recipient=recipient,
                subject=None,
                body=body,
                template_key=template_key,
                tenant_id=str(tenant_id),
            )
        )
        await session.execute(
            text(
                "UPDATE notification_deliveries SET status='sent', sent_at=:sent_at, "
                "provider_message_id=:pid, updated_at=now() WHERE id=:id"
            ),
            {
                "id": str(delivery_id),
                "sent_at": utc_now(),
                "pid": result.provider_message_id,
            },
        )
        await _mirror_to_mock_inbox(
            {
                "tenant_id": str(tenant_id),
                "to": recipient,
                "body": body,
                "template": template_key,
                "provider_message_id": result.provider_message_id,
            }
        )
    except Exception as exc:  # provider failure is not a business failure
        await session.execute(
            text(
                "UPDATE notification_deliveries SET status='failed', error=:error, "
                "updated_at=now() WHERE id=:id"
            ),
            {"id": str(delivery_id), "error": str(exc)[:500]},
        )
    return delivery_id


def render(template: str, **values: Any) -> str:
    """Minimal ``{{ name }}`` substitution; no expressions, no includes."""
    rendered = template
    for key, value in values.items():
        rendered = rendered.replace(f"{{{{ {key} }}}}", str(value))
    return rendered
