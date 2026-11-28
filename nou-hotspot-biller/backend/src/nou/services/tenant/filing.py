"""Tax filing: the numbers an ISP accountant needs each month.

The platform charges VAT on its own invoices, so the filing summary is derived from
``platform_invoices`` rather than recomputed. Rows are returned as data and as CSV,
so the same figures feed a screen and a download.

Specification: Chapter 4 §4.11.
"""

from __future__ import annotations

import csv
import io
from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

EXPORT_COLUMNS = (
    "invoice_number",
    "tenant_name",
    "period_start",
    "period_end",
    "subtotal_minor",
    "tax_minor",
    "total_minor",
    "amount_paid_minor",
    "status",
)


async def summary(session: AsyncSession, *, period_start: date, period_end: date) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT COUNT(*) AS invoices, "
                "COALESCE(SUM(subtotal_minor), 0) AS net_minor, "
                "COALESCE(SUM(tax_minor), 0) AS tax_minor, "
                "COALESCE(SUM(total_minor), 0) AS gross_minor, "
                "COALESCE(SUM(amount_paid_minor), 0) AS collected_minor "
                "FROM platform_invoices WHERE period_start = :start AND status <> 'void'"
            ),
            {"start": period_start},
        )
    ).mappings().first()
    billed = int(row["gross_minor"])
    collected = int(row["collected_minor"])
    return {
        "period_start": period_start.isoformat(),
        "period_end": period_end.isoformat(),
        "invoices": int(row["invoices"]),
        "net_minor": int(row["net_minor"]),
        "tax_minor": int(row["tax_minor"]),
        "gross_minor": billed,
        "collected_minor": collected,
        "outstanding_minor": billed - collected,
    }


async def rows(session: AsyncSession, *, period_start: date) -> list[dict[str, Any]]:
    result = (
        await session.execute(
            text(
                "SELECT i.invoice_number, t.name AS tenant_name, i.period_start, i.period_end, "
                "i.subtotal_minor, i.tax_minor, i.total_minor, i.amount_paid_minor, i.status "
                "FROM platform_invoices i JOIN tenants t ON t.id = i.tenant_id "
                "WHERE i.period_start = :start AND i.status <> 'void' "
                "ORDER BY i.invoice_number"
            ),
            {"start": period_start},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def export_csv(session: AsyncSession, *, period_start: date) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(EXPORT_COLUMNS), extrasaction="ignore")
    writer.writeheader()
    for row in await rows(session, period_start=period_start):
        writer.writerow({key: row[key] for key in EXPORT_COLUMNS})
    return buffer.getvalue()


async def outstanding_by_tenant(session: AsyncSession) -> list[dict[str, Any]]:
    rows_out = (
        await session.execute(
            text(
                "SELECT t.id, t.name, COALESCE(SUM(i.total_minor - i.amount_paid_minor), 0) "
                "AS outstanding_minor FROM tenants t "
                "LEFT JOIN platform_invoices i ON i.tenant_id = t.id "
                "AND i.status IN ('issued','partially_paid') "
                "GROUP BY t.id, t.name HAVING COALESCE(SUM(i.total_minor - i.amount_paid_minor), 0) > 0 "
                "ORDER BY outstanding_minor DESC"
            )
        )
    ).mappings().all()
    return [dict(row) for row in rows_out]
