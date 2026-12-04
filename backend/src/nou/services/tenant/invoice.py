"""Invoices the platform sends to an ISP.

Amounts are integers in minor units. An invoice is the sum of its fee entries plus
tax, minus anything written off; payments are separate rows so nothing is lost when
a partial payment happens.

Specification: Chapter 4 §4.5.
"""

from __future__ import annotationsimport uuidfrom typing import Anyfrom sqlalchemy import textfrom sqlalchemy.ext.asyncio import AsyncSessionfrom nou.core.database import coerce_bindsfrom nou.core.errors import ErrorCode, NouErrorfrom nou.utils.time import utc_nowTAX_RATE_BPS = 1600  # 16% VAT


async def next_number(session: AsyncSession, period_start: Any) -> str:
    stamp = period_start.strftime("%Y%m")
    existing = (
        await session.execute(
            text(
                "SELECT COUNT(*) FROM platform_invoices WHERE invoice_number LIKE :prefix"
            ),
            {"prefix": f"INV-{stamp}-%"},
        )
    ).scalar_one()
    return f"INV-{stamp}-{int(existing) + 1:04d}"


async def create(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    period_start: Any,
    period_end: Any,
    fee_entries: list[dict[str, Any]],
    due_days: int = 14,
    tax_rate_bps: int = TAX_RATE_BPS,
) -> dict[str, Any]:
    if not fee_entries:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="An invoice needs at least one line.")
    subtotal = sum(int(entry["amount_minor"]) for entry in fee_entries)
    tax = subtotal * tax_rate_bps // 10_000
    total = subtotal + tax
    invoice_id = uuid.uuid4()
    number = await next_number(session, period_start)
    await session.execute(
        text(
            "INSERT INTO platform_invoices "
            "(id, tenant_id, invoice_number, period_start, period_end, subtotal_minor, tax_minor, "
            "total_minor, amount_paid_minor, status, issued_at, due_at, created_at, updated_at) "
            "VALUES (:id, :tenant, :number, :start, :end, :subtotal, :tax, :total, 0, 'issued', "
            "now(), now() + make_interval(days => :due), now(), now())"
        ),
        {
            "id": str(invoice_id),
            "tenant": str(tenant_id),
            "number": number,
            "start": period_start,
            "end": period_end,
            "subtotal": subtotal,
            "tax": tax,
            "total": total,
            "due": due_days,
        },
    )
    for entry in fee_entries:
        await session.execute(
            text(
                "INSERT INTO platform_fee_entries "
                "(id, tenant_id, invoice_id, kind, quantity, unit_amount_minor, amount_minor, "
                "source_ref, description, created_at, updated_at) "
                "VALUES (:id, :tenant, :invoice, :kind, :qty, :unit, :amount, :ref, :desc, "
                "now(), now())"
            ),
            {
                "id": str(uuid.uuid4()),
                "tenant": str(tenant_id),
                "invoice": str(invoice_id),
                "kind": entry["kind"],
                "qty": entry.get("quantity", 1),
                "unit": entry.get("unit_amount_minor", entry["amount_minor"]),
                "amount": entry["amount_minor"],
                "ref": entry.get("source_ref"),
                "desc": entry.get("description"),
            },
        )
    return {"id": str(invoice_id), "invoice_number": number, "total_minor": total}


async def get(session: AsyncSession, invoice_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT i.*, t.name AS tenant_name, t.subdomain, "
                "(i.total_minor - i.amount_paid_minor) AS balance_minor "
                "FROM platform_invoices i JOIN tenants t ON t.id = i.tenant_id WHERE i.id = :id"
            ),
            {"id": str(invoice_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Invoice not found.")
    invoice = dict(row)
    invoice["lines"] = [
        dict(line)
        for line in (
            await session.execute(
                text(
                    "SELECT id, kind, quantity, unit_amount_minor, amount_minor, description "
                    "FROM platform_fee_entries WHERE invoice_id = :id ORDER BY created_at"
                ),
                {"id": str(invoice_id)},
            )
        ).mappings().all()
    ]
    return invoice


async def list_invoices(
    session: AsyncSession, *, status: str | None = None, tenant_id: uuid.UUID | None = None, limit: int = 100
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT i.id, i.invoice_number, i.tenant_id, t.name AS tenant_name, i.period_start, "
                "i.period_end, i.total_minor, i.amount_paid_minor, i.status, i.issued_at, i.due_at "
                "FROM platform_invoices i JOIN tenants t ON t.id = i.tenant_id "
                "WHERE (:status IS NULL OR i.status = :status) "
                "AND (:tenant IS NULL OR i.tenant_id = :tenant) "
                "ORDER BY i.issued_at DESC LIMIT :limit"
            ),
                        coerce_binds({
                "status": status,
                "tenant": tenant_id,
                "limit": limit,
            }),

        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def record_payment(
    session: AsyncSession,
    *,
    invoice_id: uuid.UUID,
    amount_minor: int,
    method: str,
    reference: str | None = None,
) -> dict[str, Any]:
    if amount_minor <= 0:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="Payment must be positive.")
    invoice = await get(session, invoice_id)
    if str(invoice["status"]) == "void":
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Invoice is void.")
    await session.execute(
        text(
            "INSERT INTO platform_invoice_payments "
            "(id, invoice_id, amount_minor, method, reference, received_at, created_at, updated_at) "
            "VALUES (:id, :invoice, :amount, :method, :ref, now(), now(), now())"
        ),
        {
            "id": str(uuid.uuid4()),
            "invoice": str(invoice_id),
            "amount": amount_minor,
            "method": method,
            "ref": reference,
        },
    )
    row = (
        await session.execute(
            text(
                "UPDATE platform_invoices SET amount_paid_minor = amount_paid_minor + :amount, "
                "status = CASE WHEN amount_paid_minor + :amount >= total_minor THEN 'paid' "
                "  ELSE 'partially_paid' END, "
                "paid_at = CASE WHEN amount_paid_minor + :amount >= total_minor THEN now() "
                "  ELSE paid_at END, updated_at = now() "
                "WHERE id = :id RETURNING status, amount_paid_minor, total_minor"
            ),
            {"id": str(invoice_id), "amount": amount_minor},
        )
    ).mappings().first()
    return {
        "invoice_id": str(invoice_id),
        "status": str(row["status"]),
        "amount_paid_minor": int(row["amount_paid_minor"]),
        "balance_minor": int(row["total_minor"]) - int(row["amount_paid_minor"]),
    }


async def void(session: AsyncSession, invoice_id: uuid.UUID, *, reason: str) -> dict[str, Any]:
    result = await session.execute(
        text(
            "UPDATE platform_invoices SET status = 'void', notes = :reason, updated_at = now() "
            "WHERE id = :id AND amount_paid_minor = 0 AND status <> 'void'"
        ),
        {"id": str(invoice_id), "reason": reason},
    )
    if not result.rowcount:
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Invoice cannot be voided.")
    return {"id": str(invoice_id), "status": "void"}


def is_overdue(invoice: dict[str, Any]) -> bool:
    due = invoice.get("due_at")
    return bool(due and due <= utc_now() and str(invoice.get("status")) != "paid")
