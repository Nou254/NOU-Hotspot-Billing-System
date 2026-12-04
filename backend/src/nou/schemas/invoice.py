"""Schemas: platform invoices, fee entries, adjustments and disputes.

Invoices are generated from a snapshot of the tenant's billing period, so an
invoice can always be reproduced even after live rows change (Chapter 12 §12.4).

Specification: Chapter 12, Chapter 22.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import Field

from nou.schemas.common import BaseSchema, RequestSchema, TimestampedSchema


class InvoiceLine(BaseSchema):
    kind: str
    description: str
    quantity: int = Field(default=1, ge=1)
    unit_minor: int = Field(ge=0)
    total_minor: int = Field(ge=0)


class PlatformInvoiceSummary(TimestampedSchema):
    id: uuid.UUID
    tenant_id: uuid.UUID
    invoice_number: str
    period_start: date
    period_end: date
    subtotal_minor: int = Field(ge=0)
    tax_minor: int = Field(default=0, ge=0)
    total_minor: int = Field(ge=0)
    amount_paid_minor: int = Field(default=0, ge=0)
    status: str
    due_at: datetime | None = None
    issued_at: datetime | None = None
    paid_at: datetime | None = None


class PlatformInvoiceDetail(PlatformInvoiceSummary):
    lines: list[InvoiceLine] = Field(default_factory=list)
    notes: str | None = None


class InvoiceQuery(RequestSchema):
    status: str | None = None
    tenant_id: uuid.UUID | None = None
    limit: int = Field(default=50, ge=1, le=200)


class InvoiceVoid(RequestSchema):
    reason: str = Field(min_length=3, max_length=250)


class InvoicePaymentCreate(RequestSchema):
    amount_minor: int = Field(ge=1)
    reference: str = Field(min_length=3, max_length=120)
    paid_at: datetime | None = None


class InvoicePaymentSummary(TimestampedSchema):
    id: uuid.UUID
    invoice_id: uuid.UUID
    amount_minor: int = Field(ge=0)
    reference: str
    paid_at: datetime | None = None


class AdjustmentCreate(RequestSchema):
    tenant_id: uuid.UUID
    amount_minor: int = Field(ge=-100_000_000_00, le=100_000_000_00)
    reason: str = Field(min_length=3, max_length=500)
    invoice_id: uuid.UUID | None = None


class AdjustmentSummary(TimestampedSchema):
    id: uuid.UUID
    tenant_id: uuid.UUID
    invoice_id: uuid.UUID | None = None
    amount_minor: int
    reason: str
    created_by: uuid.UUID | None = None
    applied_at: datetime | None = None


class DisputeCreate(RequestSchema):
    invoice_id: uuid.UUID
    reason: str = Field(min_length=3, max_length=1000)


class DisputeSummary(TimestampedSchema):
    id: uuid.UUID
    invoice_id: uuid.UUID
    tenant_id: uuid.UUID | None = None
    reason: str
    status: str
    resolution: str | None = None
    resolved_at: datetime | None = None


class DisputeResolve(RequestSchema):
    resolution: Literal["upheld", "rejected", "partial"]
    note: str = Field(min_length=3, max_length=1000)
    credit_minor: int = Field(default=0, ge=0)


class BillingRunResult(BaseSchema):
    period_start: date
    period_end: date
    invoices_created: int = Field(default=0, ge=0)
    invoices_skipped: int = Field(default=0, ge=0)
    total_minor: int = Field(default=0, ge=0)


class EnforcementResult(BaseSchema):
    evaluated: int = Field(default=0, ge=0)
    reminded: int = Field(default=0, ge=0)
    restricted: int = Field(default=0, ge=0)
    blocked: int = Field(default=0, ge=0)
    archived: int = Field(default=0, ge=0)


class FeeEntrySummary(TimestampedSchema):
    id: uuid.UUID
    tenant_id: uuid.UUID
    invoice_id: uuid.UUID | None = None
    kind: str
    quantity: int = Field(default=1, ge=0)
    unit_amount_minor: int = Field(default=0, ge=0)
    amount_minor: int = Field(ge=0)
    description: str | None = None
