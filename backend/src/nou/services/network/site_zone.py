"""Zones and sites: where routers physically live.

A zone groups sites for reporting and for bulk operations; a site is a building or
neighbourhood. Routers hang off sites, so moving a router between sites is the
only way coverage changes.

Specification: Chapter 7 §7.2.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.database import coerce_binds
from nou.core.errors import ErrorCode, NouError


async def list_zones(session: AsyncSession) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT z.id, z.name, z.description, z.is_active, "
                "(SELECT COUNT(*) FROM sites s WHERE s.zone_id = z.id) AS sites "
                "FROM zones z ORDER BY z.name"
            )
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def create_zone(
    session: AsyncSession, *, name: str, description: str | None = None
) -> dict[str, Any]:
    zone_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO zones (id, name, description, is_active, created_at, updated_at) "
            "VALUES (:id, :name, :description, true, now(), now())"
        ),
        {"id": str(zone_id), "name": name, "description": description},
    )
    return {"id": str(zone_id), "name": name}


async def list_sites(session: AsyncSession, *, zone_id: uuid.UUID | None = None) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT s.id, s.zone_id, z.name AS zone_name, s.name, s.address, s.latitude, "
                "s.longitude, s.is_active, "
                "(SELECT COUNT(*) FROM routers r WHERE r.site_id = s.id) AS routers "
                "FROM sites s LEFT JOIN zones z ON z.id = s.zone_id "
                "WHERE (:zone IS NULL OR s.zone_id = :zone) ORDER BY s.name"
            ),
            coerce_binds({"zone": zone_id}),
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def create_site(
    session: AsyncSession,
    *,
    name: str,
    zone_id: uuid.UUID | None = None,
    address: str | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
) -> dict[str, Any]:
    site_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO sites "
            "(id, zone_id, name, address, latitude, longitude, is_active, created_at, updated_at) "
            "VALUES (:id, :zone, :name, :address, :lat, :lng, true, now(), now())"
        ),
        {
            "id": str(site_id),
            "zone": str(zone_id) if zone_id else None,
            "name": name,
            "address": address,
            "lat": latitude,
            "lng": longitude,
        },
    )
    return {"id": str(site_id), "name": name, "zone_id": str(zone_id) if zone_id else None}


async def assign_router(
    session: AsyncSession, *, router_id: uuid.UUID, site_id: uuid.UUID | None
) -> dict[str, Any]:
    result = await session.execute(
        text(
            "UPDATE routers SET site_id = :site, updated_at = now() WHERE id = :id"
        ),
        {"id": str(router_id), "site": str(site_id) if site_id else None},
    )
    if not result.rowcount:
        raise NouError(ErrorCode.NOT_FOUND, detail="Router not found.")
    return {"router_id": str(router_id), "site_id": str(site_id) if site_id else None}


async def coverage(session: AsyncSession) -> dict[str, int]:
    row = (
        await session.execute(
            text(
                "SELECT (SELECT COUNT(*) FROM zones) AS zones, "
                "(SELECT COUNT(*) FROM sites) AS sites, "
                "(SELECT COUNT(*) FROM routers WHERE site_id IS NOT NULL) AS placed_routers"
            )
        )
    ).mappings().first()
    return {key: int(value) for key, value in dict(row).items()}
