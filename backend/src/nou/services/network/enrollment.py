"""Enrolling a router: a one-time token becomes a trusted agent.

The token is stored only as a hash, expires, and is consumed once. Until it is
consumed the router is a row with status ``pending`` and no tunnel address.

Specification: Chapter 7 §7.4.
"""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.encryption import encrypt_router_secret
from nou.core.errors import ErrorCode, NouError
from nou.utils.time import utc_now

TOKEN_TTL_HOURS = 24


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def issue_token(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    router_serial: str,
    issued_by: uuid.UUID | None = None,
    ttl_hours: int = TOKEN_TTL_HOURS,
) -> dict[str, Any]:
    """Return the plaintext token exactly once; only its hash is stored."""
    token = secrets.token_urlsafe(32)
    token_id = uuid.uuid4()
    expires_at = utc_now() + timedelta(hours=ttl_hours)
    await session.execute(
        text(
            "INSERT INTO enrollment_tokens "
            "(id, tenant_id, router_serial, token_hash, expires_at, issued_by, created_at, updated_at) "
            "VALUES (:id, :tenant, :serial, :hash, :expires, :by, now(), now())"
        ),
        {
            "id": str(token_id),
            "tenant": str(tenant_id),
            "serial": router_serial,
            "hash": hash_token(token),
            "expires": expires_at,
            "by": str(issued_by) if issued_by else None,
        },
    )
    return {"token": token, "expires_at": expires_at.isoformat(), "router_serial": router_serial}


async def redeem(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    token: str,
    serial_number: str,
    public_key: str,
    firmware_version: str | None = None,
    agent_version: str | None = None,
    tunnel_ip: str | None = None,
) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT id, router_serial, expires_at, used_at FROM enrollment_tokens "
                "WHERE token_hash = :hash AND tenant_id = :tenant FOR UPDATE"
            ),
            {"hash": hash_token(token), "tenant": str(tenant_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.UNAUTHORIZED, detail="Enrollment token is not valid.")
    if row["used_at"] is not None:
        raise NouError(ErrorCode.UNAUTHORIZED, detail="Enrollment token was already used.")
    if row["expires_at"] <= utc_now():
        raise NouError(ErrorCode.UNAUTHORIZED, detail="Enrollment token has expired.")
    if str(row["router_serial"]) != serial_number:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="Token was issued for another router.")

    registered = (
        await session.execute(
            text("SELECT id FROM routers WHERE serial_number = :serial"),
            {"serial": serial_number},
        )
    ).scalar_one_or_none()
    if registered is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Router must be registered before enrolling.")
    router_id = uuid.UUID(str(registered))

    router = (
        await session.execute(
            text(
                "UPDATE routers SET status = 'online', public_key_enc = :key, "
                "firmware_version = COALESCE(:firmware, firmware_version), "
                "agent_version = COALESCE(:agent, agent_version), "
                "tunnel_ip = COALESCE(:tunnel, tunnel_ip), last_seen_at = now(), "
                "enrolled_at = COALESCE(enrolled_at, now()), updated_at = now() "
                "WHERE id = :router RETURNING id, name, tunnel_ip"
            ),
            {
                "key": encrypt_router_secret(
                    public_key, tenant_id=str(tenant_id), router_id=str(router_id)
                ),
                "firmware": firmware_version,
                "agent": agent_version,
                "tunnel": tunnel_ip,
                "router": str(router_id),
            },
        )
    ).mappings().first()

    await session.execute(
        text("UPDATE enrollment_tokens SET used_at = now(), updated_at = now() WHERE id = :id"),
        {"id": str(row["id"])},
    )
    return {
        "router_id": str(router["id"]),
        "name": str(router["name"]),
        "tunnel_ip": router["tunnel_ip"],
        "status": "online",
    }


async def pending(session: AsyncSession, *, tenant_id: uuid.UUID) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, router_serial, expires_at, used_at, created_at FROM enrollment_tokens "
                "WHERE tenant_id = :tenant AND used_at IS NULL AND expires_at > now() "
                "ORDER BY created_at DESC"
            ),
            {"tenant": str(tenant_id)},
        )
    ).mappings().all()
    return [dict(row) for row in rows]
