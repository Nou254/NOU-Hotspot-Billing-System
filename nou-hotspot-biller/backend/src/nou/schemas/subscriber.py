"""Schemas: subscribers, their devices and their sessions.

The MSISDN is the subscriber's identity inside a tenant. It is normalised on the
way in and is never accepted in an unnormalised form by the domain.

Specification: Chapter 8, Chapter 22.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import EmailStr, Field

from nou.schemas.common import BaseSchema, RequestSchema, TimestampedSchema


class SubscriberCreate(RequestSchema):
    msisdn: str = Field(min_length=9, max_length=20)
    name: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None
    zone_id: uuid.UUID | None = None
    marketing_opt_in: bool = False
    notes: str | None = Field(default=None, max_length=2000)


class SubscriberUpdate(RequestSchema):
    name: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None
    status: str | None = Field(default=None, pattern="^(pending|active|suspended|terminated)$")
    zone_id: uuid.UUID | None = None
    marketing_opt_in: bool | None = None
    notes: str | None = Field(default=None, max_length=2000)


class SubscriberCreated(BaseSchema):
    id: uuid.UUID
    msisdn: str
    status: str


class SubscriberSummary(BaseSchema):
    id: uuid.UUID
    msisdn: str
    name: str | None = None
    status: str
    state: str | None = None
    current_period_end: datetime | None = None
    package_name: str | None = None
    lifetime_minor: int = Field(default=0, ge=0)
    created_at: datetime | None = None


class SubscriberDetail(SubscriberSummary):
    email: EmailStr | None = None
    zone_id: uuid.UUID | None = None
    marketing_opt_in: bool = False
    notes: str | None = None
    subscription_id: uuid.UUID | None = None
    current_period_start: datetime | None = None
    grace_ends_at: datetime | None = None
    price_minor: int | None = None
    updated_at: datetime | None = None


class SubscriberList(BaseSchema):
    items: list[SubscriberSummary]
    count: int = Field(ge=0)


class SubscriberDeviceSummary(TimestampedSchema):
    id: uuid.UUID
    mac_address: str
    device_name: str | None = None
    first_seen_at: datetime | None = None
    last_seen_at: datetime | None = None
    is_blocked: bool = False


class DeviceBlockUpdate(RequestSchema):
    is_blocked: bool


class SubscriberSessionSummary(BaseSchema):
    id: uuid.UUID
    ip_address: str | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    bytes_in: int = Field(default=0, ge=0)
    bytes_out: int = Field(default=0, ge=0)


class SubscriberProfile(BaseSchema):
    """What the subscriber portal shows about the signed-in person."""

    id: uuid.UUID
    msisdn: str
    name: str | None = None
    status: str
    marketing_opt_in: bool = False


class SubscriberProfileUpdate(RequestSchema):
    name: str | None = Field(default=None, max_length=120)
    marketing_opt_in: bool | None = None
