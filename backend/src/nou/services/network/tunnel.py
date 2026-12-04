"""The WireGuard tunnel between a router and the platform.

The platform only tracks the address each router holds and whether it is still
handshaking. Keys never leave the router: what is stored is the encrypted public
key, and addresses come from a fixed pool so leases are reproducible.

Specification: Chapter 7 §7.5.
"""

from __future__ import annotations

import ipaddress
import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.utils.time import utc_now

TUNNEL_CIDR = "10.88.0.0/16"
TUNNEL_NETWORK = ipaddress.ip_network(TUNNEL_CIDR)
FIRST_HOST = 2  # .1 is the platform side


async def allocate_ip(session: AsyncSession) -> str:
    used = {
        str(row)
        for row in (
            await session.execute(
                text("SELECT tunnel_ip FROM routers WHERE tunnel_ip IS NOT NULL")
            )
        ).scalars().all()
    }
    for offset, host in enumerate(TUNNEL_NETWORK.hosts()):
        if offset < FIRST_HOST:
            continue
        candidate = str(host)
        if candidate not in used:
            return candidate
    raise NouError(ErrorCode.CONFLICT, detail="Tunnel address pool is exhausted.")


async def assign(session: AsyncSession, router_id: uuid.UUID, ip: str | None = None) -> dict[str, Any]:
    address = ip or await allocate_ip(session)
    if ipaddress.ip_address(address) not in TUNNEL_NETWORK:
        raise NouError(
            ErrorCode.VALIDATION_FAILED, detail=f"Tunnel address must be inside {TUNNEL_CIDR}."
        )
    row = (
        await session.execute(
            text(
                "UPDATE routers SET tunnel_ip = :ip, updated_at = now() "
                "WHERE id = :id RETURNING id, tunnel_ip"
            ),
            {"id": str(router_id), "ip": address},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Router not found.")
    return {"router_id": str(row["id"]), "tunnel_ip": str(row["tunnel_ip"])}


async def status(session: AsyncSession, *, stale_minutes: int = 5) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, name, tunnel_ip, status, last_seen_at, "
                "CASE WHEN last_seen_at IS NOT NULL "
                "  AND last_seen_at > now() - make_interval(mins => :stale) THEN 'up' "
                "  ELSE 'down' END AS tunnel_state "
                "FROM routers WHERE tunnel_ip IS NOT NULL ORDER BY name"
            ),
            {"stale": stale_minutes},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def active_count(session: AsyncSession, *, stale_minutes: int = 5) -> int:
    return int(
        (
            await session.execute(
                text(
                    "SELECT COUNT(*) FROM routers WHERE tunnel_ip IS NOT NULL "
                    "AND last_seen_at > now() - make_interval(mins => :stale)"
                ),
                {"stale": stale_minutes},
            )
        ).scalar_one()
    )


def platform_endpoint() -> str:
    return f"{next(TUNNEL_NETWORK.hosts())}/16"


def build_hint(router_ip: str) -> dict[str, Any]:
    """What the agent needs to bring the interface up; never contains key material."""
    return {
        "interface": "nou0",
        "address": f"{router_ip}/16",
        "peer": platform_endpoint(),
        "mtu": 1420,
        "generated_at": utc_now().isoformat(),
    }
