"""Queueing commands for a router and recording what happened to them.

The insert itself is :func:`nou.services.provisioning.queue_command`; this module
adds the operator-facing reads, acknowledgement from the agent and expiry.

Specification: Chapter 12 §12.2–12.5.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.adapters.provisioning import CommandType, ProvisioningCommand
from nou.core.errors import ErrorCode, NouError
from nou.services import provisioning
from nou.services.network import router_registry
from nou.utils.time import utc_now


async def queue(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    subscription_id: uuid.UUID,
    router_id: uuid.UUID,
    command_type: str,
    payload: dict[str, Any],
    version: str,
    ttl_seconds: int = 300,
) -> dict[str, Any]:
    try:
        command = CommandType(command_type)
    except ValueError as exc:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail=f"Unknown command {command_type}.") from exc
    command_id = await provisioning.queue_command(
        session,
        subscription_id=subscription_id,
        router_id=router_id,
        command_type=command,
        payload=payload,
        version=version,
        ttl_seconds=ttl_seconds,
    )
    return {"id": str(command_id), "status": "queued", "command_type": command.value}


async def get(session: AsyncSession, command_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text("SELECT * FROM provisioning_commands WHERE id = :id"),
            {"id": str(command_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Command not found.")
    return dict(row)


async def for_router(
    session: AsyncSession, router_id: uuid.UUID, *, limit: int = 50
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, subscription_id, command_type, status, attempts, max_attempts, "
                "dispatched_at, applied_at, expires_at, last_error, created_at "
                "FROM provisioning_commands WHERE router_id = :router "
                "ORDER BY created_at DESC LIMIT :limit"
            ),
            {"router": str(router_id), "limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def outstanding(session: AsyncSession, router_id: uuid.UUID) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, command_type, payload, idempotency_key, attempts, expires_at "
                "FROM provisioning_commands WHERE router_id = :router "
                "AND status IN ('queued','dispatched') AND expires_at > now() "
                "ORDER BY created_at LIMIT 100"
            ),
            {"router": str(router_id)},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def acknowledge(
    session: AsyncSession,
    *,
    router_id: uuid.UUID,
    command_id: uuid.UUID,
    applied: bool,
    detail: str | None = None,
) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "UPDATE provisioning_commands SET status = :status, applied_at = :applied_at, "
                "last_error = :detail, updated_at = now() "
                "WHERE id = :id AND router_id = :router AND status IN ('queued','dispatched') "
                "RETURNING id, status"
            ),
            {
                "id": str(command_id),
                "router": str(router_id),
                "status": "applied" if applied else "failed",
                "applied_at": utc_now() if applied else None,
                "detail": detail,
            },
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="No outstanding command to acknowledge.")
    return {"id": str(row["id"]), "status": str(row["status"])}


async def as_agent_commands(session: AsyncSession, router_id: uuid.UUID) -> list[ProvisioningCommand]:
    """Shape queued rows for the agent, which needs the payload and not the audit trail."""
    await router_registry.get(session, router_id)
    rows = await outstanding(session, router_id)
    commands: list[ProvisioningCommand] = []
    for row in rows:
        payload = row["payload"]
        if isinstance(payload, str):
            payload = json.loads(payload)
        commands.append(
            ProvisioningCommand(
                command_id=str(row["id"]),
                tenant_id="",
                router_id=str(router_id),
                command_type=CommandType(str(row["command_type"])),
                payload=dict(payload or {}),
                expires_at_epoch=int(row["expires_at"].timestamp()),
                attempt=int(row["attempts"]) + 1,
                metadata={"idempotency_key": str(row["idempotency_key"])},
            )
        )
    return commands
