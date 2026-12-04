"""Schemas: SMS templates, deliveries, campaigns and preferences.

Every outbound message is rendered from a template and recorded in
``notification_deliveries`` before it leaves the platform, so a receipt can always
be matched to a tenant, a subscriber and a cost centre.

Specification: Chapter 13, Chapter 22.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from nou.schemas.common import BaseSchema, RequestSchema, TimestampedSchema

Channel = Literal["sms", "email", "push"]


class TemplateCreate(RequestSchema):
    key: str = Field(min_length=3, max_length=60, pattern="^[a-z0-9_]+$")
    name: str = Field(min_length=2, max_length=120)
    channel: Channel = "sms"
    body: str = Field(min_length=4, max_length=1600)
    description: str | None = Field(default=None, max_length=500)


class TemplateUpdate(RequestSchema):
    name: str | None = Field(default=None, max_length=120)
    body: str | None = Field(default=None, min_length=4, max_length=1600)
    is_active: bool | None = None


class TemplateSummary(TimestampedSchema):
    id: uuid.UUID
    key: str
    name: str
    channel: str
    body: str
    is_active: bool


class SendSms(RequestSchema):
    recipient: str = Field(min_length=9, max_length=20)
    body: str = Field(min_length=1, max_length=1600)
    template_key: str | None = None
    subscriber_id: uuid.UUID | None = None


class DeliverySummary(TimestampedSchema):
    id: uuid.UUID
    recipient: str
    channel: str
    template_key: str | None = None
    subject: str | None = None
    body: str | None = None
    status: str
    provider_message_id: str | None = None
    sent_at: datetime | None = None
    error: str | None = None


class DeliveryReceipt(RequestSchema):
    provider_message_id: str
    status: Literal["delivered", "failed", "rejected", "expired"]
    reason: str | None = Field(default=None, max_length=250)


class PreferenceUpdate(RequestSchema):
    channel: Channel = "sms"
    enabled: bool = True
    quiet_hours: dict[str, Any] = Field(default_factory=dict)


class PreferenceSummary(TimestampedSchema):
    id: uuid.UUID
    subscriber_id: uuid.UUID
    channel: str
    enabled: bool = True
    quiet_hours: dict[str, Any] = Field(default_factory=dict)


class CampaignCreate(RequestSchema):
    name: str = Field(min_length=2, max_length=120)
    template_key: str = Field(min_length=3, max_length=60)
    body: str = Field(min_length=4, max_length=1600)
    segment: Literal["all", "active", "grace", "suspended", "at_risk", "opted_in"] = "active"
    scheduled_at: datetime | None = None


class CampaignSummary(TimestampedSchema):
    id: uuid.UUID
    name: str
    template_key: str
    body: str
    segment: str
    status: str
    scheduled_at: datetime | None = None
    recipients: int = Field(default=0, ge=0)
    sent: int = Field(default=0, ge=0)
    failed: int = Field(default=0, ge=0)


class CampaignDispatchResult(BaseSchema):
    campaign_id: uuid.UUID
    queued: int = Field(ge=0)
    skipped: int = Field(ge=0)


class SmsBudgetSummary(TimestampedSchema):
    id: uuid.UUID
    period_start: datetime
    period_end: datetime
    limit_segments: int = Field(ge=0)
    used_segments: int = Field(default=0, ge=0)

    @property
    def exhausted(self) -> bool:
        return self.used_segments >= self.limit_segments


class ReminderSchedule(RequestSchema):
    days_before_expiry: int = Field(default=3, ge=1, le=30)
