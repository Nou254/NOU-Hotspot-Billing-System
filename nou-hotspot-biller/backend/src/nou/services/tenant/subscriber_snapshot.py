"""Per-tenant snapshots: the numbers billing and dashboards read.

The platform never queries inside a tenant schema. Instead the nightly job records
a snapshot row per tenant, and everything downstream reads that one row.

Specification: Chapter 4 §4.6, Chapter 15 §15.3.
"""

from __future__ import annotations

import json
import uuid
from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError

KINDS = {"daily", "monthly", "manual"}


async def record(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    metrics: dict[str, Any],
    kind: str = "daily",
    period_start: date | None = None,
    period_end: date | None = None,
) -> dict[str, Any]:
    if kind not in KINDS:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail=f"Unknown snapshot kind {kind}.")
    snapshot_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO snapshots "
            "(id, tenant_id, kind, period_start, period_end, metrics, created_at, updated_at) "
            "VALUES (:id, :tenant, :kind, :start, :end, CAST(:metrics AS jsonb), now(), now())"
        ),
        {
            "id": str(snapshot_id),
            "tenant": str(tenant_id),
            "kind": kind,
            "start": period_start or date.today(),
            "end": period_end or date.today(),
            "metrics": json.dumps(metrics),
        },
    )
    return {"id": str(snapshot_id), "kind": kind}


async def latest(session: AsyncSession, tenant_id: uuid.UUID) -> dict[str, Any] | None:
    row = (
        await session.execute(
            text(
                "SELECT id, tenant_id, kind, period_start, period_end, metrics, created_at "
                "FROM snapshots WHERE tenant_id = :id ORDER BY period_end DESC, created_at DESC "
                "LIMIT 1"
            ),
            {"id": str(tenant_id)},
        )
    ).mappings().first()
    return dict(row) if row else None


async def history(
    session: AsyncSession, tenant_id: uuid.UUID, *, limit: int = 30
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, kind, period_start, period_end, metrics, created_at FROM snapshots "
                "WHERE tenant_id = :id ORDER BY period_end DESC LIMIT :limit"
            ),
            {"id": str(tenant_id), "limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


def metric(snapshot: dict[str, Any] | None, key: str, default: int = 0) -> int:
    if not snapshot:
        return default
    metrics = snapshot.get("metrics") or {}
    if isinstance(metrics, str):
        metrics = json.loads(metrics)
    return int(metrics.get(key, default) or default)


async def platform_totals(session: AsyncSession) -> dict[str, int]:
    rows = (
        await session.execute(
            text(
                "SELECT s.tenant_id, s.metrics FROM snapshots s "
                "JOIN (SELECT tenant_id, MAX(period_end) AS latest FROM snapshots "
                "      GROUP BY tenant_id) l "
                "  ON l.tenant_id = s.tenant_id AND l.latest = s.period_end"
            )
        )
    ).mappings().all()
    totals = {"tenants": 0, "subscribers": 0, "active_subscribers": 0, "revenue_minor": 0}
    for row in rows:
        totals["tenants"] += 1
        totals["subscribers"] += metric(dict(row), "subscribers")
        totals["active_subscribers"] += metric(dict(row), "active_subscribers")
        totals["revenue_minor"] += metric(dict(row), "revenue_minor")
    return totals
