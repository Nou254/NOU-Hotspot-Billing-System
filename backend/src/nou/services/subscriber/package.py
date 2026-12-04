"""Packages: the sellable catalogue.

The ``packages`` row carries the current terms for cheap listing; the immutable
history lives in ``package_versions``. Changing a price always creates a version so
existing subscriptions keep the terms they bought.

Specification: Chapter 10 §10.2–10.4.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.services.subscriber import package_version

LIST_SQL = """
    SELECT p.id, p.code, p.name, p.description, p.is_active,
           p.price_minor, p.billing_period_months, p.speed_down_kbps, p.speed_up_kbps,
           p.device_limit, p.grace_hours, p.data_cap_mb, p.current_version_id AS version_id
      FROM packages p
"""


async def list_packages(
    session: AsyncSession, *, only_active: bool = False
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(LIST_SQL + ("WHERE p.is_active " if only_active else "") + "ORDER BY p.name")
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def get(session: AsyncSession, package_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text(LIST_SQL + " WHERE p.id = :id"), {"id": str(package_id)}
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Package not found.")
    return dict(row)


async def by_code(session: AsyncSession, code: str) -> dict[str, Any] | None:
    row = (
        await session.execute(
            text(LIST_SQL + " WHERE p.code = :code"), {"code": code}
        )
    ).mappings().first()
    return dict(row) if row else None


async def create(
    session: AsyncSession,
    *,
    code: str,
    name: str,
    description: str | None,
    version: dict[str, Any],
) -> dict[str, Any]:
    if await by_code(session, code) is not None:
        raise NouError(ErrorCode.ALREADY_EXISTS, detail="That package code is taken.")

    package_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO packages "
            "(id, code, name, description, price_minor, billing_period_months, data_cap_mb, "
            "speed_down_kbps, speed_up_kbps, device_limit, grace_hours, is_active, "
            "created_at, updated_at) "
            "VALUES (:id, :code, :name, :description, :price, :months, :cap, :down, :up, "
            ":devices, :grace, true, now(), now())"
        ),
        {
            "id": str(package_id),
            "code": code,
            "name": name,
            "description": description,
            "price": version["price_minor"],
            "months": version["billing_period_months"],
            "cap": version.get("data_cap_mb"),
            "down": version["speed_down_kbps"],
            "up": version["speed_up_kbps"],
            "devices": version["device_limit"],
            "grace": version.get("grace_hours", 0),
        },
    )
    created = await package_version.create_version(
        session, package_id=package_id, terms=version, version_label="v1"
    )
    await session.execute(
        text("UPDATE packages SET current_version_id = :version WHERE id = :id"),
        {"id": str(package_id), "version": created["id"]},
    )
    return await get(session, package_id)


async def update(
    session: AsyncSession, package_id: uuid.UUID, changes: dict[str, Any]
) -> dict[str, Any]:
    allowed = {"name", "description", "is_active"}
    values = {key: value for key, value in changes.items() if key in allowed and value is not None}
    if not values:
        return {"updated": False}
    assignments = ", ".join(f"{key} = :{key}" for key in values)
    result = await session.execute(
        text(f"UPDATE packages SET {assignments}, updated_at = now() WHERE id = :id"),  # noqa: S608
        {**values, "id": str(package_id)},
    )
    if not result.rowcount:
        raise NouError(ErrorCode.NOT_FOUND, detail="Package not found.")
    return {"updated": True, **values}


async def catalogue(session: AsyncSession) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                """
                SELECT p.id, p.code, v.id AS version_id, p.name, v.price_minor,
                       v.billing_period_months, v.speed_down_kbps, v.device_limit,
                       v.data_cap_mb
                  FROM packages p
                  JOIN package_versions v ON v.id = p.current_version_id
                 WHERE p.is_active
                 ORDER BY v.price_minor
                """
            )
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def republish(
    session: AsyncSession, *, package_id: uuid.UUID, terms: dict[str, Any]
) -> dict[str, Any]:
    """Create a new version and make it current, leaving sold versions untouched."""
    package = await get(session, package_id)
    created = await package_version.create_version(
        session, package_id=package_id, terms=terms, version_label=None
    )
    await session.execute(
        text(
            "UPDATE packages SET current_version_id = :version, price_minor = :price, "
            "billing_period_months = :months, speed_down_kbps = :down, speed_up_kbps = :up, "
            "device_limit = :devices, grace_hours = :grace, data_cap_mb = :cap, "
            "updated_at = now() WHERE id = :id"
        ),
        {
            "id": str(package_id),
            "version": created["id"],
            "price": terms["price_minor"],
            "months": terms["billing_period_months"],
            "down": terms["speed_down_kbps"],
            "up": terms["speed_up_kbps"],
            "devices": terms["device_limit"],
            "grace": terms.get("grace_hours", 0),
            "cap": terms.get("data_cap_mb"),
        },
    )
    return {"package_id": str(package["id"]), "version_id": created["id"]}
