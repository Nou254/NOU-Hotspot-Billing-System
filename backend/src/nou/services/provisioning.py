"""Provisioning: write the command, dispatch it, record the outcome.

The API never waits for a router. A command row is the durable record; the
dispatch step is retriable and ``idempotency_key`` is what the agent uses to
refuse a duplicate execution (Chapter 12 §12.5).
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.adapters.provisioning import (
    CommandOutcome,
    CommandType,
    ProvisioningCommand,
    build_provisioning_adapter,
)
from nou.utils.time import epoch_seconds, utc_now

_adapter = None


def _get_adapter():  # type: ignore[no-untyped-def]
    global _adapter
    if _adapter is None:
        _adapter = build_provisioning_adapter()
    return _adapter


def command_key(*, subscription_id: str, command_type: str, version: str) -> str:
    raw = f"{subscription_id}|{command_type}|{version}"
    return hashlib.sha256(raw.encode()).hexdigest()


async def queue_command(
    session: AsyncSession,
    *,
    subscription_id: uuid.UUID,
    router_id: uuid.UUID,
    command_type: CommandType,
    payload: dict[str, Any],
    version: str,
    ttl_seconds: int = 300,
) -> uuid.UUID:
    """Insert the command (idempotent on its key) and return its id."""
    key = command_key(
        subscription_id=str(subscription_id),
        command_type=command_type.value,
        version=version,
    )
    existing = (
        await session.execute(
            text(
                "SELECT id FROM provisioning_commands WHERE idempotency_key = :key"
            ),
            {"key": key},
        )
    ).scalar_one_or_none()
    if existing:
        return uuid.UUID(str(existing))

    command_id = uuid.uuid4()
    await session.execute(
        text(
            """
            INSERT INTO provisioning_commands
              (id, subscription_id, router_id, command_type, payload, status,
               attempts, max_attempts, idempotency_key, expires_at, created_at, updated_at)
            VALUES
              (:id, :subscription_id, :router_id, :command_type, CAST(:payload AS jsonb),
               'queued', 0, 5, :key, :expires_at, now(), now())
            """
        ),
        {
            "id": str(command_id),
            "subscription_id": str(subscription_id),
            "router_id": str(router_id),
            "command_type": command_type.value,
            "payload": __import__("json").dumps(payload),
            "key": key,
            "expires_at": utc_now() + timedelta(seconds=ttl_seconds),
        },
    )
    return command_id


async def dispatch(
    session: AsyncSession, *, command_id: uuid.UUID, tenant_id: uuid.UUID
) -> CommandOutcome:
    """Send one queued command through the adapter and record the result."""
    row = (
        await session.execute(
            text("SELECT * FROM provisioning_commands WHERE id = :id FOR UPDATE"),
            {"id": str(command_id)},
        )
    ).mappings().first()
    if row is None:
        raise LookupError("command not found")
    if row["status"] in {"applied", "expired"}:
        return CommandOutcome.APPLIED if row["status"] == "applied" else CommandOutcome.EXPIRED

    command = ProvisioningCommand(
        command_id=str(row["id"]),
        tenant_id=str(tenant_id),
        router_id=str(row["router_id"]),
        command_type=CommandType(row["command_type"]),
        payload=dict(row["payload"]),
        expires_at_epoch=epoch_seconds(row["expires_at"]),
        attempt=int(row["attempts"]) + 1,
    )
    try:
        result = await _get_adapter().dispatch(command)
    except Exception as exc:  # transport failure: retriable
        await session.execute(
            text(
                "UPDATE provisioning_commands SET attempts = attempts + 1, "
                "last_error = :error, status = CASE WHEN attempts + 1 >= max_attempts "
                "THEN 'failed' ELSE 'queued' END, updated_at = now() WHERE id = :id"
            ),
            {"id": str(row["id"]), "error": str(exc)[:500]},
        )
        return CommandOutcome.FAILED

    await session.execute(
        text(
            """
            UPDATE provisioning_commands
               SET status = :status, attempts = attempts + 1,
                   dispatched_at = COALESCE(dispatched_at, now()),
                   applied_at = :applied_at, last_error = :detail, updated_at = now()
             WHERE id = :id
            """
        ),
        {
            "id": str(row["id"]),
            "status": "applied" if result.outcome is CommandOutcome.APPLIED else "dispatched",
            "applied_at": utc_now() if result.outcome is CommandOutcome.APPLIED else None,
            "detail": result.detail,
        },
    )
    return result.outcome


async def dispatch_queued(session: AsyncSession, *, tenant_id: uuid.UUID, limit: int = 25) -> int:
    rows = (
        await session.execute(
            text(
                "SELECT id FROM provisioning_commands WHERE status IN ('queued','dispatched') "
                "AND expires_at > now() ORDER BY created_at LIMIT :limit"
            ),
            {"limit": limit},
        )
    ).scalars().all()
    applied = 0
    for command_id in rows:
        outcome = await dispatch(session, command_id=uuid.UUID(str(command_id)), tenant_id=tenant_id)
        if outcome is CommandOutcome.APPLIED:
            applied += 1
    return applied
