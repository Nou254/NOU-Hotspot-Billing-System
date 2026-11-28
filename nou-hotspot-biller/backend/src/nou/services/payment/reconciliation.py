"""Matching provider settlements to the ledger.

The nightly job imports a settlement file, matches it transaction by transaction
and leaves every difference as an open discrepancy for a human to resolve. The
matcher itself is :func:`nou.services.reporting.reconcile_settlement`; this module
supplies the file parsing and the read models.

Specification: Chapter 11 §11.7.
"""

from __future__ import annotations

import csv
import io
import uuid
from datetime import datetime
from typing import Any, Iterable

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.services import reporting
from nou.utils.money import MoneyError, parse_kes_to_minor


def _parse_amount(value: str | int) -> int:
    if isinstance(value, int):
        return value
    return parse_kes_to_minor(value)


def parse_settlement_csv(payload: str) -> list[dict[str, Any]]:
    """Read ``provider_txn_id,amount`` rows (amount in shillings or cents)."""
    reader = csv.DictReader(io.StringIO(payload.strip()))
    rows: list[dict[str, Any]] = []
    for index, raw in enumerate(reader, start=2):
        txn = (raw.get("provider_txn_id") or raw.get("transaction_id") or "").strip()
        amount = (raw.get("amount") or raw.get("amount_minor") or "").strip()
        if not txn or not amount:
            raise ValueError(f"settlement row {index}: provider_txn_id and amount are required")
        try:
            rows.append({"provider_txn_id": txn, "amount_minor": _parse_amount(amount)})
        except MoneyError as exc:
            raise ValueError(f"settlement row {index}: {exc}") from exc
    if not rows:
        raise ValueError("settlement file has no rows")
    return rows


async def import_and_reconcile(
    session: AsyncSession,
    *,
    provider: str,
    period_start: datetime,
    period_end: datetime,
    rows: Iterable[dict[str, Any]],
) -> dict[str, Any]:
    return await reporting.reconcile_settlement(
        session,
        provider=provider,
        period_start=period_start,
        period_end=period_end,
        settlement_rows=rows,
    )


async def recent_settlements(session: AsyncSession, *, limit: int = 12) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, provider, period_start, period_end, gross_minor, fees_minor, "
                "net_minor, transaction_count, imported_at, status "
                "FROM settlement_reports ORDER BY period_end DESC LIMIT :limit"
            ),
            {"limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def reconciliation_for(
    session: AsyncSession, settlement_id: uuid.UUID
) -> dict[str, Any] | None:
    row = (
        await session.execute(
            text(
                "SELECT r.id, r.settlement_report_id, r.status, r.matched_count, "
                "r.missing_count, r.extra_count, r.amount_mismatch_count, r.completed_at, "
                "r.created_at FROM payment_reconciliations r "
                "WHERE r.settlement_report_id = :id ORDER BY r.created_at DESC LIMIT 1"
            ),
            {"id": str(settlement_id)},
        )
    ).mappings().first()
    return dict(row) if row else None


async def unmatched_totals(session: AsyncSession) -> dict[str, int]:
    rows = (
        await session.execute(
            text(
                "SELECT kind, COUNT(*) AS count FROM reconciliation_discrepancies "
                "WHERE status = 'open' GROUP BY kind"
            )
        )
    ).mappings().all()
    return {str(row["kind"]): int(row["count"]) for row in rows}
