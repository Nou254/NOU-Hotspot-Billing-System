"""Tenant lifecycle: the platform's view of an ISP.

Signup itself lives in :mod:`nou.services.onboarding`, which owns schema creation
and the first admin user. This module is the operator view of the resulting
tenant and the state changes the superadmin console may make.

Specification: Chapter 3 §3.2–3.5.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.database import coerce_binds
from nou.core.errors import ErrorCode, NouError

LIVE = "active"
ALLOWED_STATUS = {"provisioning", "active", "suspended", "archived"}


async def list_tenants(
    session: AsyncSession, *, status: str | None = None, limit: int = 100
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT t.id, t.subdomain, t.name, t.legal_name, t.contact_email, "
                "t.contact_phone, t.status, t.plan_id, p.code AS plan_code, p.name AS plan_name, "
                "t.suspended_at, t.archived_at, t.created_at "
                "FROM tenants t LEFT JOIN plans p ON p.id = t.plan_id "
                "WHERE (:status IS NULL OR t.status = :status) "
                "ORDER BY t.created_at DESC LIMIT :limit"
            ),
            coerce_binds({"status": status, "limit": limit}),
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def get(session: AsyncSession, tenant_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT t.*, p.code AS plan_code, p.name AS plan_name, "
                "p.monthly_fee_minor, p.per_subscriber_fee_minor, p.max_subscribers "
                "FROM tenants t LEFT JOIN plans p ON p.id = t.plan_id WHERE t.id = :id"
            ),
            {"id": str(tenant_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Tenant not found.")
    return dict(row)


async def by_subdomain(session: AsyncSession, subdomain: str) -> dict[str, Any] | None:
    row = (
        await session.execute(
            text("SELECT id, subdomain, name, status, schema_name FROM tenants WHERE subdomain = :sub"),
            {"sub": subdomain},
        )
    ).mappings().first()
    return dict(row) if row else None


async def create(
    session: AsyncSession,
    *,
    subdomain: str,
    name: str,
    contact_email: str,
    plan_id: uuid.UUID,
    legal_name: str | None = None,
    contact_phone: str | None = None,
    schema_name: str | None = None,
) -> dict[str, Any]:
    if await by_subdomain(session, subdomain) is not None:
        raise NouError(ErrorCode.ALREADY_EXISTS, detail="That subdomain is taken.")
    tenant_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO tenants "
            "(id, subdomain, name, legal_name, contact_email, contact_phone, status, plan_id, "
            "schema_name, created_at, updated_at) "
            "VALUES (:id, :sub, :name, :legal, :email, :phone, 'provisioning', :plan, :schema, "
            "now(), now())"
        ),
        {
            "id": str(tenant_id),
            "sub": subdomain,
            "name": name,
            "legal": legal_name or name,
            "email": contact_email,
            "phone": contact_phone,
            "plan": str(plan_id),
            "schema": schema_name or f"tenant_{subdomain.replace('-', '_')}",
        },
    )
    return {"id": str(tenant_id), "status": "provisioning"}


async def set_status(
    session: AsyncSession, *, tenant_id: uuid.UUID, status: str, reason: str | None = None
) -> dict[str, Any]:
    if status not in ALLOWED_STATUS:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail=f"Unknown tenant status {status}.")
    current = await get(session, tenant_id)
    if str(current["status"]) == "archived" and status != "archived":
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Archived tenants are final.")

    await session.execute(
        text(
            "UPDATE tenants SET status = :status, "
            "suspended_at = CASE WHEN :status = 'suspended' THEN now() "
            "  WHEN :status = 'active' THEN NULL ELSE suspended_at END, "
            "archived_at = CASE WHEN :status = 'archived' THEN now() ELSE archived_at END, "
            "updated_at = now() WHERE id = :id"
        ),
        {"id": str(tenant_id), "status": status},
    )
    await session.execute(
        text(
            "INSERT INTO audit_log "
            "(id, actor_type, tenant_id, action, entity_type, entity_id, after, created_at) "
            "VALUES (:id, 'system', :tenant, 'tenant.status_changed', 'tenant', :tenant, "
            "CAST(:after AS jsonb), now())"
        ),
        {
            "id": str(uuid.uuid4()),
            "tenant": str(tenant_id),
            "after": __import__("json").dumps({"status": status, "reason": reason}),
        },
    )
    return {"id": str(tenant_id), "status": status}


async def summary(session: AsyncSession) -> dict[str, int]:
    rows = (
        await session.execute(text("SELECT status, COUNT(*) AS total FROM tenants GROUP BY status"))
    ).mappings().all()
    counts = {str(row["status"]): int(row["total"]) for row in rows}
    counts["total"] = sum(counts.values())
    return counts


async def overview(session: AsyncSession, tenant_id: uuid.UUID) -> dict[str, Any]:
    tenant = await get(session, tenant_id)
    snapshot = (
        await session.execute(
            text(
                "SELECT kind, period_start, period_end, metrics FROM snapshots "
                "WHERE tenant_id = :id ORDER BY period_end DESC LIMIT 1"
            ),
            {"id": str(tenant_id)},
        )
    ).mappings().first()
    outstanding = (
        await session.execute(
            text(
                "SELECT COALESCE(SUM(total_minor - amount_paid_minor), 0) FROM platform_invoices "
                "WHERE tenant_id = :id AND status <> 'paid'"
            ),
            {"id": str(tenant_id)},
        )
    ).scalar_one()
    return {
        "tenant": tenant,
        "latest_snapshot": dict(snapshot) if snapshot else None,
        "outstanding_minor": int(outstanding),
    }
