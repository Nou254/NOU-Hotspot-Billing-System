"""Schemas: payments, channels, mandates, refunds and reconciliation.

Every amount is integer minor units and every status string matches
``payment_transactions.status`` exactly. A callback body is never trusted before
signature verification.

Specification: Chapter 11, Chapter 22.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from nou.schemas.common import BaseSchema, RequestSchema, TimestampedSchema

PaymentStatus = Literal["pending", "succeeded", "failed", "cancelled", "reversed"]


class PaymentInitiate(RequestSchema):
    msisdn: str = Field(min_length=9, max_length=20)
    package_version_id: uuid.UUID
    channel_id: uuid.UUID | None = None


class PaymentInitiated(BaseSchema):
    payment_id: uuid.UUID
    provider_txn_id: str | None = None
    status: str
    amount_minor: int = Field(ge=0)
    account_reference: str
    checkout_url: str | None = None
    reused: bool = False


class PaymentStatusView(BaseSchema):
    id: uuid.UUID
    status: str
    amount_minor: int = Field(ge=0)
    provider_txn_id: str | None = None
    verified_at: datetime | None = None
    subscription_state: str | None = None
    current_period_end: datetime | None = None


class PaymentSummary(BaseSchema):
    id: uuid.UUID
    amount_minor: int = Field(ge=0)
    status: str
    provider: str
    provider_txn_id: str | None = None
    phone: str | None = None
    initiated_at: datetime | None = None
    verified_at: datetime | None = None
    subscriber_name: str | None = None


class PaymentList(BaseSchema):
    items: list[PaymentSummary]
    count: int = Field(ge=0)


class CallbackResult(BaseSchema):
    payment_id: uuid.UUID
    status: str
    duplicate: bool = False
    subscription: dict[str, Any] | None = None


class PaymentChannelSummary(TimestampedSchema):
    id: uuid.UUID
    kind: str
    display_name: str
    shortcode: str | None = None
    status: str
    is_default: bool = False


class PaymentChannelCreate(RequestSchema):
    kind: Literal["mpesa", "airtel", "equity", "card", "bank"]
    display_name: str = Field(min_length=2, max_length=80)
    shortcode: str | None = Field(default=None, max_length=20)
    credentials: dict[str, Any] = Field(default_factory=dict)
    is_default: bool = False


class ChannelVerification(RequestSchema):
    verified: bool
    note: str | None = Field(default=None, max_length=250)


class RefundCreate(RequestSchema):
    payment_id: uuid.UUID
    amount_minor: int = Field(ge=1)
    reason: str = Field(min_length=3, max_length=500)


class RefundSummary(TimestampedSchema):
    id: uuid.UUID
    payment_id: uuid.UUID
    amount_minor: int = Field(ge=0)
    status: str
    reason: str
    requested_by: uuid.UUID | None = None
    processed_at: datetime | None = None


class MandateCreate(RequestSchema):
    msisdn: str = Field(min_length=9, max_length=20)
    channel_id: uuid.UUID
    package_version_id: uuid.UUID


class MandateSummary(TimestampedSchema):
    id: uuid.UUID
    subscriber_id: uuid.UUID
    channel_id: uuid.UUID
    status: str
    next_charge_at: datetime | None = None


class DiscrepancySummary(TimestampedSchema):
    id: uuid.UUID
    kind: str
    status: str
    expected_minor: int | None = None
    actual_minor: int | None = None
    provider_txn_id: str | None = None
    note: str | None = None


class DiscrepancyResolve(RequestSchema):
    resolution: Literal["accepted", "adjusted", "escalated"]
    note: str = Field(min_length=3, max_length=500)


class ReconciliationResult(BaseSchema):
    settlement_id: uuid.UUID | None = None
    matched: int = Field(default=0, ge=0)
    missing: int = Field(default=0, ge=0)
    amount_mismatch: int = Field(default=0, ge=0)
    duplicates: int = Field(default=0, ge=0)


class SettlementSummary(TimestampedSchema):
    id: uuid.UUID
    provider: str
    period_start: datetime | None = None
    period_end: datetime | None = None
    gross_minor: int = Field(default=0, ge=0)
    fees_minor: int = Field(default=0, ge=0)
    net_minor: int = Field(default=0, ge=0)
    status: str


class VerificationSweepResult(BaseSchema):
    checked: int = Field(default=0, ge=0)
    confirmed: int = Field(default=0, ge=0)
    failed: int = Field(default=0, ge=0)
