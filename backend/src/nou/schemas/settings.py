"""Schemas: tenant settings, business profile and portal configuration.

Settings are JSON documents keyed by a stable name (``business``, ``portal``,
``payments``, ``sms``). Unknown keys are rejected so a typo cannot silently write
a setting nothing reads.

Specification: Chapter 22 §22.7.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import EmailStr, Field

from nou.schemas.common import BaseSchema, RequestSchema


class SettingItem(BaseSchema):
    key: str
    value: dict[str, Any]
    updated_at: datetime | None = None


class SettingCollection(BaseSchema):
    items: dict[str, Any] = Field(default_factory=dict)


class SettingUpdate(RequestSchema):
    key: str = Field(min_length=2, max_length=60, pattern="^[a-z0-9_.]+$")
    value: dict[str, Any]


class SettingBulkUpdate(RequestSchema):
    items: list[SettingUpdate] = Field(min_length=1, max_length=50)


class BusinessProfile(RequestSchema):
    legal_name: str | None = Field(default=None, max_length=160)
    trading_name: str | None = Field(default=None, max_length=120)
    kra_pin: str | None = Field(default=None, max_length=20)
    support_phone: str | None = Field(default=None, max_length=20)
    support_email: EmailStr | None = None
    physical_address: str | None = Field(default=None, max_length=250)
    county: str | None = Field(default=None, max_length=80)


class PortalConfig(RequestSchema):
    headline: str | None = Field(default=None, max_length=120)
    subheadline: str | None = Field(default=None, max_length=250)
    support_phone: str | None = Field(default=None, max_length=20)
    terms_url: str | None = Field(default=None, max_length=500)
    show_speed: bool = True
    show_data_cap: bool = False


class PaymentSettings(RequestSchema):
    default_channel_id: uuid.UUID | None = None
    allow_manual_verification: bool = False
    settlement_account: str | None = Field(default=None, max_length=60)
    minimum_amount_minor: int = Field(default=1000, ge=1)


class SmsSettings(RequestSchema):
    sender_id: str | None = Field(default=None, max_length=11)
    monthly_budget_minor: int = Field(default=0, ge=0)
    reminder_days_before_expiry: int = Field(default=3, ge=1, le=30)
    send_payment_receipts: bool = True


class PortalConfiguration(BaseSchema):
    """Everything the captive portal bootstrap endpoint returns."""

    tenant: dict[str, str]
    branding: dict[str, Any] = Field(default_factory=dict)
    packages: list[dict[str, Any]] = Field(default_factory=list)
    channels: list[dict[str, Any]] = Field(default_factory=list)
    portal_host: str | None = None
