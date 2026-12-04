"""The routers an ISP owns, and what the platform last heard from each.

A router is only ever ``online`` because it said so; the platform does not probe
routers on its own. ``last_seen_at`` going stale is what flips it to ``offline``.

Specification: Chapter 7 §7.3–7.5.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.utils.time import utc_now

ONLINE_WINDOW_MINUTES = 10


async def list_routers(session: AsyncSession) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT r.id, r.name, r.serial_number, r.model, r.status, r.firmware_version, "
                "r.agent_version, r.tunnel_ip, r.last_seen_at, r.enrolled_at, s.name AS site_name "
                "FROM routers r LEFT JOIN sites s ON s.id = r.site_id ORDER BY r.name"
            )
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def get(session: AsyncSession, router_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT r.*, s.name AS site_name FROM routers r "
                "LEFT JOIN sites s ON s.id = r.site_id WHERE r.id = :id"
            ),
            {"id": str(router_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Router not found.")
    return dict(row)


async def register(
    session: AsyncSession,
    *,
    name: str,
    serial_number: str,
    site_id: uuid.UUID | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    existing = (
        await session.execute(
            text("SELECT id FROM routers WHERE serial_number = :serial"),
            {"serial": serial_number},
        )
    ).scalar_one_or_none()
    if existing:
        raise NouError(ErrorCode.ALREADY_EXISTS, detail="That serial number is registered.")

    router_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO routers "
            "(id, site_id, name, serial_number, model, status, created_at, updated_at) "
            "VALUES (:id, :site, :name, :serial, :model, 'pending', now(), now())"
        ),
        {
            "id": str(router_id),
            "site": str(site_id) if site_id else None,
            "name": name,
            "serial": serial_number,
            "model": model,
        },
    )
    return {"id": str(router_id), "status": "pending"}


async def set_status(session: AsyncSession, router_id: uuid.UUID, status: str) -> dict[str, Any]:
    result = await session.execute(
        text("UPDATE routers SET status = :status, updated_at = now() WHERE id = :id"),
        {"id": str(router_id), "status": status},
    )
    if not result.rowcount:
        raise NouError(ErrorCode.NOT_FOUND, detail="Router not found.")
    return {"id": str(router_id), "status": status}


async def heartbeat(
    session: AsyncSession,
    *,
    router_id: uuid.UUID,
    firmware_version: str | None = None,
    wan_ip: str | None = None,
    health: dict[str, Any] | None = None,
) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "UPDATE routers SET status = 'online', last_seen_at = now(), "
                "firmware_version = COALESCE(:firmware, firmware_version), "
                "wan_ip = COALESCE(:wan, wan_ip), updated_at = now() "
                "WHERE id = :id RETURNING id, name"
            ),
            {
                "id": str(router_id),
                "firmware": firmware_version,
                "wan": wan_ip,
            },
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Router not found.")
    if health is not None:
        await session.execute(
            text(
                "INSERT INTO router_health_checks "
                "(id, router_id, collected_at, reachable, uptime_seconds, active_sessions, "
                "cpu_percent, memory_percent) "
                "VALUES (:id, :router, now(), true, :uptime, :sessions, :cpu, :memory)"
            ),
            {
                "id": str(uuid.uuid4()),
                "router": str(router_id),
                "uptime": health.get("uptime_seconds"),
                "sessions": health.get("active_sessions"),
                "cpu": health.get("cpu_percent"),
                "memory": health.get("memory_percent"),
            },
        )
    return {"id": str(row["id"]), "name": row["name"], "status": "online", "seen_at": utc_now().isoformat()}


async def mark_stale_offline(session: AsyncSession, *, grace_minutes: int = ONLINE_WINDOW_MINUTES) -> int:
    result = await session.execute(
        text(
            "UPDATE routers SET status = 'offline', updated_at = now() "
            "WHERE status = 'online' "
            "AND (last_seen_at IS NULL OR last_seen_at < now() - make_interval(mins => :grace))"
        ),
        {"grace": grace_minutes},
    )
    return int(result.rowcount or 0)


async def health_history(session: AsyncSession, router_id: uuid.UUID, *, limit: int = 50) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, collected_at, reachable, uptime_seconds, active_sessions, "
                "cpu_percent, memory_percent FROM router_health_checks "
                "WHERE router_id = :id ORDER BY collected_at DESC LIMIT :limit"
            ),
            {"id": str(router_id), "limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]
