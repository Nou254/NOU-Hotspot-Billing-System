"""Bringing a tenant's schema up and keeping it that way.

Schema creation is done by :mod:`nou.services.onboarding`; this module reports
whether the result is actually usable and drives ``provisioning`` to ``active``.

Specification: Chapter 3 §3.3.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError

REQUIRED_TABLES = ("subscribers", "subscriptions", "packages", "payment_transactions", "routers")


async def schema_ready(session: AsyncSession, schema_name: str) -> bool:
    rows = (
        await session.execute(
            text(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = :schema"
            ),
            {"schema": schema_name},
        )
    ).scalars().all()
    present = set(rows)
    return all(table in present for table in REQUIRED_TABLES)


async def missing_tables(session: AsyncSession, schema_name: str) -> list[str]:
    rows = (
        await session.execute(
            text("SELECT table_name FROM information_schema.tables WHERE table_schema = :schema"),
            {"schema": schema_name},
        )
    ).scalars().all()
    present = set(rows)
    return [table for table in REQUIRED_TABLES if table not in present]


async def activate(session: AsyncSession, tenant_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text("SELECT id, schema_name, status FROM tenants WHERE id = :id"),
            {"id": str(tenant_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Tenant not found.")
    missing = await missing_tables(session, str(row["schema_name"]))
    if missing:
        raise NouError(
            ErrorCode.CONFLICT,
            detail=f"Tenant schema is incomplete: {', '.join(missing)}.",
        )
    await session.execute(
        text("UPDATE tenants SET status = 'active', updated_at = now() WHERE id = :id"),
        {"id": str(tenant_id)},
    )
    return {"id": str(tenant_id), "status": "active", "schema_name": str(row["schema_name"])}


async def status(session: AsyncSession, tenant_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text("SELECT id, schema_name, status FROM tenants WHERE id = :id"),
            {"id": str(tenant_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Tenant not found.")
    missing = await missing_tables(session, str(row["schema_name"]))
    return {
        "tenant_id": str(row["id"]),
        "status": str(row["status"]),
        "schema_name": str(row["schema_name"]),
        "ready": not missing,
        "missing_tables": missing,
    }


async def pending(session: AsyncSession) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, subdomain, name, schema_name, created_at FROM tenants "
                "WHERE status = 'provisioning' ORDER BY created_at"
            )
        )
    ).mappings().all()
    return [dict(row) for row in rows]
