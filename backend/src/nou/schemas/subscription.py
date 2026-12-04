"""Schemas: subscription state, renewals, vouchers and lifecycle jobs.

The state machine is ``pending_payment → active → grace → suspended → ended``;
the only legal writers are payment verification, the clock and an explicit ISP
action (Chapter 9 §9.4).

Specification: Chapter 9, Chapter 22.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import Field

from nou.schemas.common import BaseSchema, RequestSchema, TimestampedSchema

SubscriptionState = Literal["pending_payment", "active", "grace", "suspended", "ended"]


class SubscriptionSummary(TimestampedSchema):
    id: uuid.UUID
    subscriber_id: uuid.UUID
    package_version_id: uuid.UUID
    state: str
    current_period_start: datetime | None = None
    current_period_end: datetime | None = None
    grace_ends_at: datetime | None = None
    auto_renew: bool = False
    renewal_count: int = 0


class SubscriptionDetail(SubscriptionSummary):
    package_name: str | None = None
    price_minor: int | None = None
    speed_down_kbps: int | None = None
    device_limit: int | None = None


class SubscriptionCustomerView(BaseSchema):
    """The subscriber portal's subscription card."""

    id: uuid.UUID
    state: str
    current_period_start: datetime | None = None
    current_period_end: datetime | None = None
    grace_ends_at: datetime | None = None
    auto_renew: bool = False
    package_name: str
    price_minor: int = Field(ge=0)
    speed_down_kbps: int | None = None
    device_limit: int | None = None


class RenewalRequest(RequestSchema):
    package_version_id: uuid.UUID
    channel_id: uuid.UUID | None = None


class AutoRenewUpdate(RequestSchema):
    auto_renew: bool


class StateChangeRequest(RequestSchema):
    state: SubscriptionState
    reason: str = Field(min_length=3, max_length=250)


class GraceExtensionRequest(RequestSchema):
    hours: int = Field(ge=1, le=336)
    reason: str = Field(min_length=3, max_length=250)


class GraceExtensionSummary(TimestampedSchema):
    id: uuid.UUID
    subscription_id: uuid.UUID
    hours: int = Field(ge=1)
    reason: str
    granted_by: uuid.UUID | None = None


class ActivationResult(BaseSchema):
    subscription_id: uuid.UUID
    state: str
    current_period_start: datetime
    current_period_end: datetime


class LifecycleScanResult(BaseSchema):
    to_grace: int = Field(default=0, ge=0)
    to_suspended: int = Field(default=0, ge=0)
    to_ended: int = Field(default=0, ge=0)
    abandoned: int = Field(default=0, ge=0)


class AtRiskItem(BaseSchema):
    subscription_id: uuid.UUID
    state: str
    current_period_end: datetime | None = None
    grace_ends_at: datetime | None = None
    subscriber_id: uuid.UUID
    msisdn: str
    name: str | None = None
    package_name: str | None = None
    price_minor: int | None = None


class ReminderResult(BaseSchema):
    sent: int = Field(ge=0)


class VoucherBatchCreate(RequestSchema):
    package_version_id: uuid.UUID
    quantity: int = Field(ge=1, le=5000)
    prefix: str = Field(default="NOU", min_length=2, max_length=8)
    expires_in_days: int | None = Field(default=None, ge=1, le=365)


class VoucherSummary(TimestampedSchema):
    id: uuid.UUID
    code: str
    status: str
    batch_id: uuid.UUID
    redeemed_by: uuid.UUID | None = None
    redeemed_at: datetime | None = None
    expires_at: datetime | None = None


class VoucherRedeemRequest(RequestSchema):
    msisdn: str = Field(min_length=9, max_length=20)
    code: str = Field(min_length=4, max_length=24)
    pin: str = Field(min_length=4, max_length=12)


class VoucherRedemption(BaseSchema):
    redeemed: bool = True
    subscription: ActivationResult
