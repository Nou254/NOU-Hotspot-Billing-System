"""Revenue reporting and settlement reconciliation.

All figures are integer minor units. MRR counts active plus grace
subscriptions at their current package price — grace is still contracted
revenue, and excluding it would understate the month.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any, Iterable

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.utils.time import add_months, utc_now


async def revenue_summary(
    session: AsyncSession, *, period_start: datetime, period_end: datetime
) -> dict[str, Any]:
    active = (
        await session.execute(
            text(
                """
                SELECT COUNT(*) AS count, COALESCE(SUM(v.price_minor), 0) AS mrr
                  FROM subscriptions s
                  JOIN package_versions v ON v.id = s.package_version_id
                 WHERE s.state IN ('active','grace')
                """
            )
        )
    ).mappings().one()

    ended = (
        await session.execute(
            text(
                "SELECT COUNT(*) FROM subscriptions WHERE state='ended' "
                "AND ended_at >= :start AND ended_at < :end"
            ),
            {"start": period_start, "end": period_end},
        )
    ).scalar_one()

    collected = (
        await session.execute(
            text(
                "SELECT COUNT(*) AS count, COALESCE(SUM(amount_minor), 0) AS total "
                "FROM payment_transactions WHERE status='succeeded' "
                "AND verified_at >= :start AND verified_at < :end"
            ),
            {"start": period_start, "end": period_end},
        )
    ).mappings().one()

    started = (
        await session.execute(
            text(
                "SELECT COUNT(*) FROM subscriptions WHERE current_period_start >= :start "
                "AND current_period_start < :end"
            ),
            {"start": period_start, "end": period_end},
        )
    ).scalar_one()

    active_count = int(active["count"])
    mrr = int(active["mrr"])
    base = active_count + int(ended) or 1
    return {
        "period": {
            "start": period_start.isoformat(),
            "end": period_end.isoformat(),
        },
        "mrr_minor": mrr,
        "arr_minor": mrr * 12,
        "active_subscriptions": active_count,
        "new_subscriptions": int(started),
        "churned_subscriptions": int(ended),
        "churn_rate_percent": round(int(ended) / base * 100, 2),
        "arpu_minor": int(mrr / active_count) if active_count else 0,
        "collected_minor": int(collected["total"]),
        "payment_count": int(collected["count"]),
    }


async def monthly_trend(session: AsyncSession, *, months: int = 6) -> list[dict[str, Any]]:
    now = utc_now()
    trend: list[dict[str, Any]] = []
    for offset in range(months - 1, -1, -1):
        start = add_months(now.replace(day=1, hour=0, minute=0, second=0, microsecond=0), offset)
        end = add_months(start, 1)
        trend.append(
            await revenue_summary(session, period_start=start, period_end=end)
        )
    return trend


async def reconcile_settlement(
    session: AsyncSession,
    *,
    provider: str,
    period_start: datetime,
    period_end: datetime,
    settlement_rows: Iterable[dict[str, Any]],
) -> dict[str, Any]:
    """Match a provider settlement file against the ledger.

    ``missing_in_ledger`` — the provider took money we never recorded.
    ``missing_in_settlement`` — we recorded money the provider did not settle.
    """
    settlement = {str(row["provider_txn_id"]): int(row["amount_minor"]) for row in settlement_rows}
    ledger_rows = (
        await session.execute(
            text(
                "SELECT id, provider_txn_id, amount_minor FROM payment_transactions "
                "WHERE provider = :provider AND status = 'succeeded' "
                "AND verified_at >= :start AND verified_at < :end"
            ),
            {"provider": provider, "start": period_start, "end": period_end},
        )
    ).mappings().all()
    ledger = {str(row["provider_txn_id"]): row for row in ledger_rows}

    report_id = uuid.uuid4()
    gross = sum(settlement.values())
    await session.execute(
        text(
            """
            INSERT INTO settlement_reports
              (id, provider, period_start, period_end, gross_minor, fees_minor, net_minor,
               transaction_count, imported_at, source_filename, created_at, updated_at)
            VALUES (:id, :provider, :start, :end, :gross, 0, :gross, :count, now(), NULL, now(), now())
            """
        ),
        {
            "id": str(report_id),
            "provider": provider,
            "start": period_start,
            "end": period_end,
            "gross": gross,
            "count": len(settlement),
        },
    )
    reconciliation_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO payment_reconciliations "
            "(id, settlement_report_id, status, matched_count, missing_count, extra_count, "
            "amount_mismatch_count, created_at, updated_at) "
            "VALUES (:id, :report_id, 'running', 0, 0, 0, 0, now(), now())"
        ),
        {"id": str(reconciliation_id), "report_id": str(report_id)},
    )

    matched = mismatch = missing_ledger = missing_settlement = 0
    for txn_id, amount in settlement.items():
        row = ledger.get(txn_id)
        if row is None:
            kind, status = "missing_in_ledger", "open"
            missing_ledger += 1
            expected, actual = amount, None
        elif int(row["amount_minor"]) != amount:
            kind, status = "amount_mismatch", "open"
            mismatch += 1
            expected, actual = int(row["amount_minor"]), amount
        else:
            matched += 1
            continue
        await session.execute(
            text(
                "INSERT INTO reconciliation_discrepancies "
                "(id, reconciliation_id, kind, provider_txn_id, payment_id, expected_minor, "
                "actual_minor, status, created_at, updated_at) "
                "VALUES (:id, :recon, :kind, :txn, :payment_id, :expected, :actual, :status, now(), now())"
            ),
            {
                "id": str(uuid.uuid4()),
                "recon": str(reconciliation_id),
                "kind": kind,
                "txn": txn_id,
                "payment_id": str(row["id"]) if row is not None else None,
                "expected": expected,
                "actual": actual,
                "status": status,
            },
        )

    for txn_id, row in ledger.items():
        if txn_id not in settlement:
            missing_settlement += 1
            await session.execute(
                text(
                    "INSERT INTO reconciliation_discrepancies "
                    "(id, reconciliation_id, kind, provider_txn_id, payment_id, expected_minor, "
                    "actual_minor, status, created_at, updated_at) "
                    "VALUES (:id, :recon, 'missing_in_settlement', :txn, :payment_id, "
                    ":expected, NULL, 'open', now(), now())"
                ),
                {
                    "id": str(uuid.uuid4()),
                    "recon": str(reconciliation_id),
                    "txn": txn_id,
                    "payment_id": str(row["id"]),
                    "expected": int(row["amount_minor"]),
                },
            )

    await session.execute(
        text(
            "UPDATE payment_reconciliations SET status='completed', matched_count=:matched, "
            "missing_count=:missing, extra_count=:extra, amount_mismatch_count=:mismatch, "
            "completed_at=now(), updated_at=now() WHERE id=:id"
        ),
        {
            "id": str(reconciliation_id),
            "matched": matched,
            "missing": missing_ledger,
            "extra": missing_settlement,
            "mismatch": mismatch,
        },
    )
    return {
        "reconciliation_id": str(reconciliation_id),
        "settlement_report_id": str(report_id),
        "matched": matched,
        "missing_in_ledger": missing_ledger,
        "missing_in_settlement": missing_settlement,
        "amount_mismatch": mismatch,
        "gross_minor": gross,
    }


async def open_discrepancies(session: AsyncSession) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT d.*, r.settlement_report_id FROM reconciliation_discrepancies d "
                "JOIN payment_reconciliations r ON r.id = d.reconciliation_id "
                "WHERE d.status = 'open' ORDER BY d.created_at DESC LIMIT 200"
            )
        )
    ).mappings().all()
    return [dict(row) for row in rows]


def period_bounds(now: datetime | None = None) -> tuple[datetime, datetime]:
    moment = now or datetime.now(UTC)
    start = moment.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return start, add_months(start, 1)
