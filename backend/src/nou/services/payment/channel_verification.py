"""Payment channels: enrolment, verification and default selection.

Only a verified channel may take money. Credentials are encrypted at rest with
the tenant as associated data, so a dump of one tenant's rows cannot be replayed
against another tenant's provider account.

Specification: Chapter 11 §11.2, Chapter 23 §23.4.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Mapping
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.encryption import encrypt_provider_credentials
from nou.core.errors import ErrorCode, NouError

_VERIFIABLE_KINDS = {
    "mpesa_paybill",
    "mpesa_till",
    "mpesa_send_money",
    "bank_transfer",
    "card",
    "cash",
}


async def list_channels(
    session: AsyncSession, *, only_verified: bool = False
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, kind, display_name, shortcode, account_prefix, status, "
                "verified_at, is_default, created_at "
                "FROM payment_channels "
                + ("WHERE status = 'verified' " if only_verified else "")
                + "ORDER BY is_default DESC, created_at"
            )
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def create_channel(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    kind: str,
    display_name: str,
    shortcode: str | None,
    credentials: Mapping[str, Any],
    is_default: bool,
) -> dict[str, Any]:
    if kind not in _VERIFIABLE_KINDS:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail=f"Unsupported channel kind {kind}.")
    channel_id = uuid.uuid4()
    envelope = encrypt_provider_credentials(
        json.dumps(credentials, default=str), tenant_id=str(tenant_id), provider=kind
    )
    if is_default:
        await session.execute(
            text("UPDATE payment_channels SET is_default = false, updated_at = now()")
        )
    await session.execute(
        text(
            "INSERT INTO payment_channels "
            "(id, kind, display_name, shortcode, credentials_enc, status, is_default, "
            "created_at, updated_at) "
            "VALUES (:id, :kind, :name, :shortcode, :creds, 'pending', :is_default, now(), now())"
        ),
        {
            "id": str(channel_id),
            "kind": kind,
            "name": display_name,
            "shortcode": shortcode,
            "creds": envelope,
            "is_default": is_default,
        },
    )
    return {
        "id": str(channel_id),
        "kind": kind,
        "display_name": display_name,
        "status": "pending",
        "is_default": is_default,
    }


async def set_verification(
    session: AsyncSession,
    *,
    channel_id: uuid.UUID,
    verified: bool,
    verified_by: uuid.UUID | None = None,
    note: str | None = None,
) -> dict[str, Any]:
    status = "verified" if verified else "rejected"
    result = await session.execute(
        text(
            "UPDATE payment_channels SET status = :status, verified_at = "
            "CASE WHEN :verified THEN now() ELSE NULL END, verified_by = :by, "
            "updated_at = now() WHERE id = :id"
        ),
        {
            "id": str(channel_id),
            "status": status,
            "verified": verified,
            "by": str(verified_by) if verified_by else None,
        },
    )
    if not result.rowcount:
        raise NouError(ErrorCode.NOT_FOUND, detail="Payment channel not found.")
    return {"id": str(channel_id), "status": status, "note": note}


async def default_channel(session: AsyncSession) -> Mapping[str, Any] | None:
    return (
        await session.execute(
            text(
                "SELECT id, kind, display_name, shortcode FROM payment_channels "
                "WHERE status = 'verified' ORDER BY is_default DESC, created_at LIMIT 1"
            )
        )
    ).mappings().first()


async def make_default(session: AsyncSession, channel_id: uuid.UUID) -> None:
    row = (
        await session.execute(
            text("SELECT status FROM payment_channels WHERE id = :id"),
            {"id": str(channel_id)},
        )
    ).scalar_one_or_none()
    if row != "verified":
        raise NouError(ErrorCode.PAYMENT_CHANNEL_UNVERIFIED)
    await session.execute(
        text("UPDATE payment_channels SET is_default = (id = :id), updated_at = now()"),
        {"id": str(channel_id)},
    )
