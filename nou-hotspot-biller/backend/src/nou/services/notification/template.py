"""Message templates.

Templates are versioned rows, not code, so a tenant can change wording without a
deploy. Rendering lives in :mod:`nou.services.notification.renderer`; this module
only stores and fetches.

Specification: Chapter 13 §13.3.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError

DEFAULT_TEMPLATES: dict[str, str] = {
    "payment_success": (
        "Hi {{ name }}, payment of KES {{ amount }} received. Your internet is active "
        "until {{ period_end }}. SafariNet."
    ),
    "payment_failed": (
        "Hi {{ name }}, your payment did not go through. Pay again from the portal to "
        "stay connected."
    ),
    "subscription_expiring": (
        "Hi {{ name }}, your {{ package }} ends on {{ period_end }}. Renew to stay connected."
    ),
    "subscription_expired": (
        "Hi {{ name }}, your internet has expired. Renew from the portal to reconnect."
    ),
    "otp_login": "Your SafariNet code is {{ code }}. It expires in 5 minutes.",
    "voucher_redeemed": "Voucher accepted. You are online until {{ period_end }}.",
}


async def list_templates(session: AsyncSession, *, channel: str | None = None) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, key, channel, version, subject, body, locale, created_at, updated_at "
                "FROM notification_templates WHERE (:channel IS NULL OR channel = :channel) "
                "ORDER BY key, version DESC"
            ),
            {"channel": channel},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def latest(session: AsyncSession, key: str, *, channel: str = "sms") -> dict[str, Any] | None:
    row = (
        await session.execute(
            text(
                "SELECT id, key, channel, version, subject, body, locale "
                "FROM notification_templates WHERE key = :key AND channel = :channel "
                "ORDER BY version DESC LIMIT 1"
            ),
            {"key": key, "channel": channel},
        )
    ).mappings().first()
    return dict(row) if row else None


async def upsert(
    session: AsyncSession,
    *,
    key: str,
    channel: str,
    body: str,
    subject: str | None = None,
    locale: str = "en",
) -> dict[str, Any]:
    current = await latest(session, key, channel=channel)
    version = int(current["version"]) + 1 if current else 1
    template_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO notification_templates "
            "(id, key, channel, version, subject, body, locale, created_at, updated_at) "
            "VALUES (:id, :key, :channel, :version, :subject, :body, :locale, now(), now())"
        ),
        {
            "id": str(template_id),
            "key": key,
            "channel": channel,
            "version": version,
            "subject": subject,
            "body": body,
            "locale": locale,
        },
    )
    return {"id": str(template_id), "key": key, "version": version}


async def seed_defaults(session: AsyncSession) -> int:
    """Install the stock templates a new tenant needs; existing keys are kept."""
    created = 0
    for key, body in DEFAULT_TEMPLATES.items():
        if await latest(session, key) is None:
            await upsert(session, key=key, channel="sms", body=body)
            created += 1
    return created


async def body_for(
    session: AsyncSession, key: str, *, fallback: str | None = None
) -> str:
    template = await latest(session, key)
    if template is not None:
        return str(template["body"])
    if fallback is not None:
        return fallback
    raise NouError(ErrorCode.NOT_FOUND, detail=f"No template for {key}.")
