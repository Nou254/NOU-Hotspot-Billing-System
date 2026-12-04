"""Immutable package versions.

A version is locked the moment a subscription references it. Locking is enforced
here and in the database; a locked version is never updated, only superseded.

Specification: Chapter 10 §10.3.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError

TERM_KEYS = (
    "price_minor",
    "billing_period_months",
    "speed_down_kbps",
    "speed_up_kbps",
    "device_limit",
    "grace_hours",
    "data_cap_mb",
)


async def list_versions(
    session: AsyncSession, package_id: uuid.UUID
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, package_id, version, name, price_minor, billing_period_months, "
                "speed_down_kbps, speed_up_kbps, device_limit, grace_hours, data_cap_mb, "
                "effective_from, locked_at, created_at, updated_at "
                "FROM package_versions WHERE package_id = :id "
                "ORDER BY effective_from DESC"
            ),
            {"id": str(package_id)},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def get(session: AsyncSession, version_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT v.*, p.code, p.name AS package_name, p.is_active AS package_active "
                "FROM package_versions v JOIN packages p ON p.id = v.package_id "
                "WHERE v.id = :id"
            ),
            {"id": str(version_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Package version not found.")
    return dict(row)


async def next_label(session: AsyncSession, package_id: uuid.UUID) -> str:
    count = (
        await session.execute(
            text("SELECT COUNT(*) FROM package_versions WHERE package_id = :id"),
            {"id": str(package_id)},
        )
    ).scalar_one()
    return f"v{int(count) + 1}"


async def create_version(
    session: AsyncSession,
    *,
    package_id: uuid.UUID,
    terms: dict[str, Any],
    version_label: str | None = None,
) -> dict[str, Any]:
    if version_label is None:
        version_label = await next_label(session, package_id)
    version_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO package_versions "
            "(id, package_id, version, name, price_minor, billing_period_months, data_cap_mb, "
            "speed_down_kbps, speed_up_kbps, device_limit, grace_hours, effective_from, "
            "created_at, updated_at) "
            "VALUES (:id, :package, :version, :name, :price, :months, :cap, :down, :up, "
            ":devices, :grace, now(), now(), now())"
        ),
        {
            "id": str(version_id),
            "package": str(package_id),
            "version": version_label,
            "name": terms.get("name"),
            "price": terms["price_minor"],
            "months": terms["billing_period_months"],
            "cap": terms.get("data_cap_mb"),
            "down": terms["speed_down_kbps"],
            "up": terms["speed_up_kbps"],
            "devices": terms["device_limit"],
            "grace": terms.get("grace_hours", 0),
        },
    )
    return {"id": str(version_id), "version": version_label}


async def lock_if_sold(session: AsyncSession, version_id: uuid.UUID) -> bool:
    """Lock a version once any subscription references it. Returns whether locked."""
    sold = (
        await session.execute(
            text("SELECT 1 FROM subscriptions WHERE package_version_id = :id LIMIT 1"),
            {"id": str(version_id)},
        )
    ).scalar_one_or_none()
    if sold is None:
        return False
    await session.execute(
        text(
            "UPDATE package_versions SET locked_at = COALESCE(locked_at, now()), "
            "updated_at = now() WHERE id = :id"
        ),
        {"id": str(version_id)},
    )
    return True


async def effective_terms(
    session: AsyncSession, subscription_id: uuid.UUID
) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT v.id AS version_id, v.price_minor, v.billing_period_months, "
                "v.speed_down_kbps, v.speed_up_kbps, v.device_limit, v.grace_hours, "
                "v.data_cap_mb, p.id AS package_id, p.name AS package_name, "
                "s.current_period_end "
                "FROM subscriptions s "
                "JOIN package_versions v ON v.id = s.package_version_id "
                "JOIN packages p ON p.id = v.package_id "
                "WHERE s.id = :id"
            ),
            {"id": str(subscription_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Subscription not found.")
    return dict(row)
