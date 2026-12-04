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

from nou.core.database import coerce_binds  # noqa: F401  # kept for other callers in this module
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


def _setting_key(key: str, channel: str) -> str:
    return f"notification_template:{key}:{channel}"


async def _has_tenant_settings(session: AsyncSession) -> bool:
    return (
        await session.execute(text("SELECT to_regclass('tenant_settings')"))
    ).scalar_one_or_none() is not None


async def _override(session: AsyncSession, key: str, channel: str) -> dict[str, Any] | None:
    """The tenant's own version, stored in ``tenant_settings``.

    Templates are tenant content. The shared table holds the platform defaults;
    a tenant override lives in its own schema so one ISP's wording can never
    leak into another's messages.
    """
    if not await _has_tenant_settings(session):
        return None
    row = (
        await session.execute(
            text(
                "SELECT id, value, updated_at FROM tenant_settings WHERE key = :key"
            ),
            {"key": _setting_key(key, channel)},
        )
    ).mappings().first()
    if row is None:
        return None
    value = row["value"]
    if isinstance(value, str):
        import json

        value = json.loads(value)
    return {
        "id": str(row["id"]),
        "key": key,
        "channel": channel,
        "version": int(value.get("version", 1)),
        "subject": value.get("subject"),
        "body": value.get("body", ""),
        "locale": value.get("locale", "en-KE"),
        "updated_at": row["updated_at"],
    }


async def list_templates(
    session: AsyncSession, *, channel: str | None = None
) -> list[dict[str, Any]]:
    overrides: list[dict[str, Any]] = []
    if await _has_tenant_settings(session):
        rows = (
            await session.execute(
                text(
                    "SELECT id, key, value, updated_at FROM tenant_settings "
                    "WHERE key LIKE 'notification_template:%' ORDER BY key"
                )
            )
        ).mappings().all()
        import json

        for row in rows:
            parts = str(row["key"]).split(":", 2)
            if len(parts) != 3:
                continue
            _prefix, template_key, row_channel = parts
            if channel and row_channel != channel:
                continue
            value = row["value"]
            if isinstance(value, str):
                value = json.loads(value)
            overrides.append(
                {
                    "id": str(row["id"]),
                    "key": template_key,
                    "channel": row_channel,
                    "version": int(value.get("version", 1)),
                    "subject": value.get("subject"),
                    "body": value.get("body", ""),
                    "locale": value.get("locale", "en-KE"),
                    "updated_at": row["updated_at"],
                    "source": "tenant",
                }
            )
    rows = (
        await session.execute(
            text(
                "SELECT id, key, channel, version, subject, body, locale, created_at, updated_at "
                "FROM notification_templates "
                "WHERE (:channel IS NULL OR channel = CAST(:channel AS text)) "
                "ORDER BY key, version DESC"
            ),
            {"channel": channel if channel is not None else ""},
        )
    ).mappings().all()
    seen = {(row["key"], row["channel"]) for row in overrides}
    result: list[dict[str, Any]] = overrides
    for row in rows:
        if (row["key"], row["channel"]) in seen:
            continue
        result.append({**dict(row), "source": "platform"})
    return result


async def latest(session: AsyncSession, key: str, *, channel: str = "sms") -> dict[str, Any] | None:
    override = await _override(session, key, channel)
    if override is not None:
        return override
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
    if not await _has_tenant_settings(session):
        raise NouError(
            ErrorCode.NOT_FOUND,
            detail="Templates must be edited inside a tenant schema.",
        )
    template_id = uuid.uuid4()
    value = {
        "body": body,
        "subject": subject,
        "locale": locale,
        "version": version,
    }
    row = (
        await session.execute(
            text(
                "INSERT INTO tenant_settings (id, key, value, updated_by, created_at, updated_at) "
                "VALUES (:id, :key, CAST(:value AS jsonb), 'template-api', now(), now()) "
                "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, "
                "updated_at = now() RETURNING id"
            ),
            {
                "id": str(template_id),
                "key": _setting_key(key, channel),
                "value": __import__("json").dumps(value),
            },
        )
    ).scalar_one()
    return {"id": str(row), "key": key, "version": version}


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
