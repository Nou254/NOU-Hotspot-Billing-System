"""Open reconciliation differences and how they are closed.

Every discrepancy carries a kind that says who is wrong: the provider took money
we never recorded, or we recorded money the provider never settled. Resolving one
requires a note, because the next audit will ask why.

Specification: Chapter 11 §11.7, Chapter 12 §12.6.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.database import coerce_binds
from nou.core.errors import ErrorCode, NouError

RESOLUTIONS = frozenset({"accepted", "adjusted", "escalated"})


async def open_discrepancies(
    session: AsyncSession, *, kind: str | None = None, limit: int = 100
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, reconciliation_id, kind, provider_txn_id, payment_id, "
                "expected_minor, actual_minor, status, notes, created_at "
                "FROM reconciliation_discrepancies "
                "WHERE status = 'open' AND (:kind IS NULL OR kind = :kind) "
                "ORDER BY created_at DESC LIMIT :limit"
            ),
            coerce_binds({"kind": kind, "limit": limit}),
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def resolve(
    session: AsyncSession,
    *,
    discrepancy_id: uuid.UUID,
    resolution: str,
    note: str,
    resolved_by: uuid.UUID | None = None,
) -> dict[str, Any]:
    if resolution not in RESOLUTIONS:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="Unknown resolution.")
    row = (
        await session.execute(
            text(
                "UPDATE reconciliation_discrepancies "
                "SET status = :status, notes = :note, resolved_by = :by, resolved_at = now(), "
                "updated_at = now() "
                "WHERE id = :id AND status = 'open' "
                "RETURNING id, kind, provider_txn_id"
            ),
            {
                "id": str(discrepancy_id),
                "status": resolution,
                "note": note,
                "by": str(resolved_by) if resolved_by else None,
            },
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Open discrepancy not found.")
    return {"id": str(row["id"]), "kind": row["kind"], "status": resolution}


async def summary(session: AsyncSession) -> dict[str, Any]:
    rows = (
        await session.execute(
            text(
                "SELECT kind, status, COUNT(*) AS count, "
                "COALESCE(SUM(ABS(COALESCE(expected_minor, 0) - COALESCE(actual_minor, 0))), 0) "
                "AS exposure_minor "
                "FROM reconciliation_discrepancies GROUP BY kind, status"
            )
        )
    ).mappings().all()
    by_kind: dict[str, int] = {}
    by_status: dict[str, int] = {}
    exposure = 0
    for row in rows:
        by_kind[str(row["kind"])] = by_kind.get(str(row["kind"]), 0) + int(row["count"])
        by_status[str(row["status"])] = by_status.get(str(row["status"]), 0) + int(row["count"])
        if row["status"] == "open":
            exposure += int(row["exposure_minor"])
    return {
        "by_kind": by_kind,
        "by_status": by_status,
        "open_exposure_minor": exposure,
    }
