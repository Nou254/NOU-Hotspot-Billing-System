"""Deliveries: sending, recording and reporting one message.

``nou.services.notifications.send_sms`` owns the provider call; this module is
what the API and campaigns use, and it keeps the SMS budget in step with what was
actually sent.

Specification: Chapter 13 §13.2–13.5.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.database import coerce_binds
from nou.core.errors import ErrorCode, NouError
from nou.services import notifications
from nou.services.notification import renderer, template
from nou.utils.phone import PhoneError, normalise_phone

DEFAULT_SEGMENT_COST_MINOR = 80


async def send(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    recipient: str,
    body: str,
    subscriber_id: uuid.UUID | None = None,
    template_key: str | None = None,
) -> dict[str, Any]:
    try:
        phone = normalise_phone(recipient)
    except PhoneError as exc:
        raise NouError(ErrorCode.INVALID_PHONE) from exc
    parts = renderer.segments(body)
    delivery_id = await notifications.send_sms(
        session,
        tenant_id=tenant_id,
        recipient=phone,
        body=body,
        subscriber_id=subscriber_id,
        template_key=template_key,
    )
    await session.execute(
        text(
            "INSERT INTO sms_usage "
            "(id, subscriber_id, purpose, segments, cost_minor, sent_at, created_at, updated_at) "
            "VALUES (:id, :subscriber, :purpose, :segments, :cost, now(), now(), now())"
        ),
        {
            "id": str(uuid.uuid4()),
            "subscriber": str(subscriber_id) if subscriber_id else None,
            "purpose": template_key or "transactional",
            "segments": parts,
            "cost": parts * DEFAULT_SEGMENT_COST_MINOR,
        },
    )
    await session.execute(
        text(
            "UPDATE sms_budgets SET used_segments = used_segments + :parts, updated_at = now() "
            "WHERE period_start <= now() AND period_end >= now()"
        ),
        {"parts": parts},
    )
    return {"delivery_id": str(delivery_id), "segments": parts, "recipient": phone}


async def send_template(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    recipient: str,
    key: str,
    values: dict[str, Any],
    subscriber_id: uuid.UUID | None = None,
    fallback: str | None = None,
) -> dict[str, Any]:
    body_template = await template.body_for(session, key, fallback=fallback)
    body = renderer.render(body_template, values)
    return await send(
        session,
        tenant_id=tenant_id,
        recipient=recipient,
        body=body,
        subscriber_id=subscriber_id,
        template_key=key,
    )


async def get(session: AsyncSession, delivery_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT id, subscriber_id, channel, template_key, recipient, subject, body, "
                "status, provider_message_id, sent_at, error, created_at, updated_at "
                "FROM notification_deliveries WHERE id = :id"
            ),
            {"id": str(delivery_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Delivery not found.")
    return dict(row)


async def recent(
    session: AsyncSession, *, limit: int = 50, status: str | None = None
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, recipient, channel, template_key, status, provider_message_id, "
                "sent_at, error, created_at FROM notification_deliveries "
                "WHERE (:status IS NULL OR status = :status) "
                "ORDER BY created_at DESC LIMIT :limit"
            ),
            coerce_binds({"status": status, "limit": limit}),
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def mark(
    session: AsyncSession, *, delivery_id: uuid.UUID, status: str, error: str | None = None
) -> None:
    await session.execute(
        text(
            "UPDATE notification_deliveries SET status = :status, error = :error, "
            "sent_at = COALESCE(sent_at, now()), updated_at = now() WHERE id = :id"
        ),
        {"id": str(delivery_id), "status": status, "error": error},
    )
