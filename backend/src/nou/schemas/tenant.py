"""Schemas: tenants, branding, settings and platform lifecycle.

A tenant is the isolation boundary; its status gates every request
(``active``, ``grace``, ``blocked``, ``archived``). Nothing here accepts a schema
name — the schema is always derived from the tenant UUID.

Specification: Chapter 4, Chapter 22.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import EmailStr, Field

from nou.schemas.common import BaseSchema, RequestSchema, TimestampedSchema

TenantStatus = Literal["pending", "active", "grace", "blocked", "archived"]


class TenantSignup(RequestSchema):
    organisation: str = Field(min_length=2, max_length=120)
    subdomain: str = Field(min_length=3, max_length=31, pattern="^[a-z0-9][a-z0-9-]*$")
    email: EmailStr
    phone: str
    owner_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=10, max_length=200)
    plan_code: str = Field(default="starter", max_length=40)


class TenantSummary(TimestampedSchema):
    id: uuid.UUID
    name: str
    subdomain: str
    status: str
    plan_id: uuid.UUID | None = None
    created_at: datetime


class TenantDetail(TenantSummary):
    legal_name: str | None = None
    contact_email: EmailStr | None = None
    contact_phone: str | None = None
    branding: dict[str, Any] = Field(default_factory=dict)
    settings: dict[str, Any] = Field(default_factory=dict)
    suspended_at: datetime | None = None
    archived_at: datetime | None = None


class TenantList(BaseSchema):
    items: list[TenantSummary]
    count: int = Field(ge=0)


class TenantStatusUpdate(RequestSchema):
    status: TenantStatus
    reason: str = Field(min_length=3, max_length=250)


class TenantBrandingUpdate(RequestSchema):
    display_name: str | None = Field(default=None, max_length=120)
    primary_colour: str | None = Field(default=None, pattern="^#[0-9A-Fa-f]{6}$")
    support_phone: str | None = Field(default=None, max_length=20)
    support_email: EmailStr | None = None
    logo_url: str | None = Field(default=None, max_length=500)


class TenantBranding(BaseSchema):
    subdomain: str
    name: str
    branding: dict[str, Any] = Field(default_factory=dict)


class TenantPlanSummary(TimestampedSchema):
    id: uuid.UUID
    code: str
    name: str
    monthly_fee_minor: int = Field(ge=0)
    per_subscriber_fee_minor: int = Field(ge=0)
    included_subscribers: int = Field(ge=0)
    max_subscribers: int | None = None
    is_active: bool = True


class TenantHealth(BaseSchema):
    tenant: str
    status: str
    server_time: datetime
    window: datetime
    routers_online: int = Field(default=0, ge=0)
    active_subscriptions: int = Field(default=0, ge=0)


class OnboardingStep(BaseSchema):
    key: str
    title: str
    completed: bool
    detail: str | None = None


class OnboardingChecklist(BaseSchema):
    tenant: str
    steps: list[OnboardingStep]
    completed: int = Field(ge=0)
    total: int = Field(ge=0)


class TenantUsage(BaseSchema):
    period_start: date
    period_end: date
    subscribers: int = Field(ge=0)
    active_subscriptions: int = Field(ge=0)
    routers: int = Field(ge=0)
    revenue_minor: int = Field(ge=0)
    sms_sent: int = Field(ge=0)
