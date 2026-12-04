"""The plans an ISP can be placed on.

A plan is pricing plus limits: a monthly fee, a per-subscriber fee, an allowance
and a ceiling. Plans are never deleted, only deactivated, because invoices refer
to them historically.

Specification: Chapter 4 §4.4.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError


async def list_plans(session: AsyncSession, *, active_only: bool = False) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, code, name, monthly_fee_minor, per_subscriber_fee_minor, "
                "included_subscribers, max_subscribers, features, is_active, "
                "(SELECT COUNT(*) FROM tenants t WHERE t.plan_id = plans.id) AS tenants "
                "FROM plans WHERE (:active_only = false OR is_active) ORDER BY monthly_fee_minor"
            ),
            {"active_only": active_only},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def get(session: AsyncSession, plan_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text("SELECT * FROM plans WHERE id = :id"), {"id": str(plan_id)}
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Plan not found.")
    return dict(row)


async def by_code(session: AsyncSession, code: str) -> dict[str, Any] | None:
    row = (
        await session.execute(text("SELECT * FROM plans WHERE code = :code"), {"code": code})
    ).mappings().first()
    return dict(row) if row else None


async def create(
    session: AsyncSession,
    *,
    code: str,
    name: str,
    monthly_fee_minor: int,
    per_subscriber_fee_minor: int = 0,
    included_subscribers: int = 0,
    max_subscribers: int | None = None,
    features: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if await by_code(session, code) is not None:
        raise NouError(ErrorCode.ALREADY_EXISTS, detail="That plan code exists.")
    plan_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO plans "
            "(id, code, name, monthly_fee_minor, per_subscriber_fee_minor, "
            "included_subscribers, max_subscribers, features, is_active, created_at, updated_at) "
            "VALUES (:id, :code, :name, :fee, :per_sub, :included, :max, "
            "CAST(:features AS jsonb), true, now(), now())"
        ),
        {
            "id": str(plan_id),
            "code": code,
            "name": name,
            "fee": monthly_fee_minor,
            "per_sub": per_subscriber_fee_minor,
            "included": included_subscribers,
            "max": max_subscribers,
            "features": __import__("json").dumps(features or {}),
        },
    )
    return {"id": str(plan_id), "code": code}


async def deactivate(session: AsyncSession, plan_id: uuid.UUID) -> dict[str, Any]:
    in_use = (
        await session.execute(
            text("SELECT COUNT(*) FROM tenants WHERE plan_id = :id AND status <> 'archived'"),
            {"id": str(plan_id)},
        )
    ).scalar_one()
    if int(in_use):
        raise NouError(
            ErrorCode.CONFLICT, detail="Plan still has tenants; move them before deactivating."
        )
    await session.execute(
        text("UPDATE plans SET is_active = false, updated_at = now() WHERE id = :id"),
        {"id": str(plan_id)},
    )
    return {"id": str(plan_id), "is_active": False}


def monthly_charge(plan: dict[str, Any], subscriber_count: int) -> int:
    """Base fee plus per-subscriber fee for everyone above the allowance."""
    billable = max(0, subscriber_count - int(plan["included_subscribers"]))
    return int(plan["monthly_fee_minor"]) + billable * int(plan["per_subscriber_fee_minor"])
