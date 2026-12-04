"""Tax filing for the platform's own invoices.

The figures are derived from ``platform_invoices``; the CSV is the same data in
the shape an accountant imports.

Specification: Chapter 4 §4.11.
"""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Response
from sqlalchemy import text

from nou.core.database import get_session_factory
from nou.core.errors import ErrorCode, NouError
from nou.services.tenant import filing

router = APIRouter(prefix="/filing", tags=["superadmin"])


def _period(period: str) -> tuple[date, date]:
    try:
        year, month = (int(part) for part in period.split("-", 1))
        start = date(year, month, 1)
    except (ValueError, TypeError) as exc:
        raise NouError(
            ErrorCode.VALIDATION_FAILED, detail="Period must be YYYY-MM."
        ) from exc
    end = date(year + (month == 12), month % 12 + 1, 1)
    return start, end


@router.get("/outstanding")
async def outstanding() -> dict[str, object]:
    async with get_session_factory()() as session:
        rows = await filing.outstanding_by_tenant(session)
        total = (
            await session.execute(
                text(
                    "SELECT COALESCE(SUM(total_minor - amount_paid_minor), 0) "
                    "FROM public.platform_invoices "
                    "WHERE status IN ('issued','partially_paid')"
                )
            )
        ).scalar_one()
    return {"items": rows, "total_outstanding_minor": int(total)}


@router.get("/{period}")
async def filing_summary(period: str) -> dict[str, object]:
    start, end = _period(period)
    async with get_session_factory()() as session:
        summary = await filing.summary(session, period_start=start, period_end=end)
        rows = await filing.rows(session, period_start=start)
    return {"summary": summary, "items": rows}


@router.get("/{period}/export")
async def filing_export(period: str) -> Response:
    start, _end = _period(period)
    async with get_session_factory()() as session:
        payload = await filing.export_csv(session, period_start=start)
    return Response(
        content=payload,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="nou-filing-{period}.csv"'},
    )
