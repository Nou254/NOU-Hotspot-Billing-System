"""What the router agent sends and gets back on each sync.

One round trip carries the heartbeat, the acknowledgements and the commands that
are due, so an agent behind a flaky link does not need three requests to stay in
step.

Specification: Chapter 7 §7.6.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.services.network import command_queue, router_registry, walled_garden
from nou.utils.time import utc_now

PROTOCOL_VERSION = "1.0"


async def sync(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    router_id: uuid.UUID,
    firmware_version: str | None = None,
    health: dict[str, Any] | None = None,
    acknowledgements: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Handle one agent poll: record the heartbeat, apply acks, return work."""
    router = await router_registry.get(session, router_id)
    if str(router["status"]) == "pending":
        raise NouError(ErrorCode.UNAUTHORIZED, detail="Router is not enrolled.")

    await router_registry.heartbeat(
        session,
        router_id=router_id,
        firmware_version=firmware_version,
        health=health,
    )

    applied = 0
    for ack in acknowledgements or []:
        command_id = ack.get("command_id")
        if not command_id:
            continue
        try:
            await command_queue.acknowledge(
                session,
                router_id=router_id,
                command_id=uuid.UUID(str(command_id)),
                applied=bool(ack.get("applied")),
                detail=ack.get("detail"),
            )
            applied += 1
        except NouError:
            continue  # a stale acknowledgement must not break the sync

    commands = await command_queue.as_agent_commands(session, router_id)
    garden = await walled_garden.as_agent_payload(session)

    return {
        "protocol_version": PROTOCOL_VERSION,
        "router_id": str(router_id),
        "acknowledged": applied,
        "commands": [
            {
                "command_id": command.command_id,
                "command_type": command.command_type.value,
                "payload": command.payload,
                "idempotency_key": command.metadata.get("idempotency_key"),
                "expires_at": command.expires_at_epoch,
                "attempt": command.attempt,
            }
            for command in commands
        ],
        "walled_garden": garden,
        "server_time": utc_now().isoformat(),
    }


def require_protocol(version: str | None) -> str:
    if version and version.split(".")[0] != PROTOCOL_VERSION.split(".")[0]:
        raise NouError(
            ErrorCode.VALIDATION_FAILED,
            detail=f"Agent protocol {version} is not supported.",
        )
    return version or PROTOCOL_VERSION
