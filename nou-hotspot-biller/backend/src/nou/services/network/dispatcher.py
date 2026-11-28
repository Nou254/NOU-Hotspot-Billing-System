"""Pushing queued commands out to routers.

Dispatch is retriable and idempotent: :func:`nou.services.provisioning.dispatch`
refuses to re-run an applied command and the agent refuses a duplicate key.

Specification: Chapter 12 §12.4.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.services import provisioning

BATCH_SIZE = 25


async def ready(session: AsyncSession, *, limit: int = BATCH_SIZE) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT c.id, c.router_id, c.command_type, r.name AS router_name, r.status "
                "FROM provisioning_commands c JOIN routers r ON r.id = c.router_id "
                "WHERE c.status IN ('queued','dispatched') AND c.expires_at > now() "
                "ORDER BY c.created_at LIMIT :limit"
            ),
            {"limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def dispatch_one(
    session: AsyncSession, *, tenant_id: uuid.UUID, command_id: uuid.UUID
) -> dict[str, Any]:
    outcome = await provisioning.dispatch(session, command_id=command_id, tenant_id=tenant_id)
    return {"id": str(command_id), "outcome": outcome.value}


async def run(session: AsyncSession, *, tenant_id: uuid.UUID, limit: int = BATCH_SIZE) -> dict[str, int]:
    """Dispatch a batch. Routers that are offline keep their commands queued."""
    totals = {"attempted": 0, "applied": 0, "failed": 0, "deferred": 0}
    for command in await ready(session, limit=limit):
        if str(command["status"]) == "offline":
            totals["deferred"] += 1
            continue
        totals["attempted"] += 1
        try:
            result = await provisioning.dispatch(
                session, command_id=uuid.UUID(str(command["id"])), tenant_id=tenant_id
            )
        except LookupError:
            totals["failed"] += 1
            continue
        if result.value == "applied":
            totals["applied"] += 1
        elif result.value == "failed":
            totals["failed"] += 1
        else:
            totals["deferred"] += 1
    return totals


async def drain_router(
    session: AsyncSession, *, tenant_id: uuid.UUID, router_id: uuid.UUID
) -> dict[str, int]:
    """Dispatch everything outstanding for one router; used on agent sync."""
    rows = (
        await session.execute(
            text(
                "SELECT id FROM provisioning_commands WHERE router_id = :router "
                "AND status IN ('queued','dispatched') AND expires_at > now() "
                "ORDER BY created_at LIMIT 100"
            ),
            {"router": str(router_id)},
        )
    ).scalars().all()
    totals = {"attempted": 0, "applied": 0}
    for command_id in rows:
        outcome = await provisioning.dispatch(
            session, command_id=uuid.UUID(str(command_id)), tenant_id=tenant_id
        )
        totals["attempted"] += 1
        if outcome.value == "applied":
            totals["applied"] += 1
    return totals
