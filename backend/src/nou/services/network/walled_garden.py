"""The walled garden: what an unpaid device may still reach.

The captive portal and the payment provider's hosts must stay reachable after a
subscription lapses, otherwise a customer cannot pay to reconnect. Everything
else is blocked by the router.

Specification: Chapter 11 §11.4.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError

SETTING_KEY = "walled_garden"
DEFAULT_ENTRIES: list[str] = ["portal.local", "*.safaricom.co.ke", "*.mpesa.co.ke"]


async def list_entries(session: AsyncSession) -> list[str]:
    row = (
        await session.execute(
            text("SELECT value FROM tenant_settings WHERE key = :key"),
            {"key": SETTING_KEY},
        )
    ).scalar_one_or_none()
    if row is None:
        return list(DEFAULT_ENTRIES)
    if isinstance(row, str):
        try:
            row = json.loads(row)
        except json.JSONDecodeError:
            return list(DEFAULT_ENTRIES)
    return [str(item) for item in (row or [])]


async def replace(
    session: AsyncSession, entries: list[str], *, updated_by: uuid.UUID | None = None
) -> list[str]:
    cleaned: list[str] = []
    for entry in entries:
        value = entry.strip().lower()
        if not value:
            continue
        if " " in value or len(value) > 253:
            raise NouError(ErrorCode.VALIDATION_FAILED, detail=f"Invalid host {entry!r}.")
        if value not in cleaned:
            cleaned.append(value)

    existing = (
        await session.execute(
            text("SELECT id FROM tenant_settings WHERE key = :key"), {"key": SETTING_KEY}
        )
    ).scalar_one_or_none()
    payload = json.dumps(cleaned)
    if existing:
        await session.execute(
            text(
                "UPDATE tenant_settings SET value = CAST(:value AS jsonb), updated_by = :by, "
                "updated_at = now() WHERE key = :key"
            ),
            {"value": payload, "key": SETTING_KEY, "by": str(updated_by) if updated_by else None},
        )
    else:
        await session.execute(
            text(
                "INSERT INTO tenant_settings (id, key, value, updated_by, created_at, updated_at) "
                "VALUES (:id, :key, CAST(:value AS jsonb), :by, now(), now())"
            ),
            {
                "id": str(uuid.uuid4()),
                "key": SETTING_KEY,
                "value": payload,
                "by": str(updated_by) if updated_by else None,
            },
        )
    return cleaned


async def add(session: AsyncSession, entry: str, *, updated_by: uuid.UUID | None = None) -> list[str]:
    return await replace(session, [*await list_entries(session), entry], updated_by=updated_by)


async def remove(
    session: AsyncSession, entry: str, *, updated_by: uuid.UUID | None = None
) -> list[str]:
    target = entry.strip().lower()
    current = [item for item in await list_entries(session) if item != target]
    return await replace(session, current, updated_by=updated_by)


async def as_agent_payload(session: AsyncSession) -> dict[str, Any]:
    entries = await list_entries(session)
    return {
        "allow": entries,
        "mode": "allowlist",
        "block_all_else": True,
    }
