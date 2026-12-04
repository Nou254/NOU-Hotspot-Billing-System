"""Schemas: revenue reporting, dashboards and scheduled exports.

Reports read through the reporting service, which never returns another tenant's
rows and never mixes minor units with floats.

Specification: Chapter 14, Chapter 22.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import Field

from nou.schemas.common import BaseSchema, RequestSchema, TimestampedSchema

ReportKind = Literal["revenue", "subscribers", "churn", "routers", "sms", "platform"]


class RevenueSummary(BaseSchema):
    period_start: date
    period_end: date
    gross_minor: int = Field(ge=0)
    refunds_minor: int = Field(default=0, ge=0)
    net_minor: int = Field(ge=0)
    transactions: int = Field(default=0, ge=0)
    average_minor: int = Field(default=0, ge=0)


class TrendPoint(BaseSchema):
    month: date
    revenue_minor: int = Field(default=0, ge=0)
    transactions: int = Field(default=0, ge=0)


class TrendSeries(BaseSchema):
    items: list[TrendPoint]
    months: int = Field(ge=1)


class SubscriptionBreakdown(BaseSchema):
    active: int = Field(default=0, ge=0)
    grace: int = Field(default=0, ge=0)
    suspended: int = Field(default=0, ge=0)
    pending: int = Field(default=0, ge=0)
    ended: int = Field(default=0, ge=0)


class DashboardSummary(BaseSchema):
    tenant: str
    subscriptions: SubscriptionBreakdown
    revenue_this_month_minor: int = Field(default=0, ge=0)
    routers: dict[str, int] = Field(default_factory=dict)
    open_discrepancies: int = Field(default=0, ge=0)


class ReportQuery(RequestSchema):
    start: date | None = None
    end: date | None = None
    kind: ReportKind = "revenue"


class ScheduledReportRequest(RequestSchema):
    kind: ReportKind
    cadence: Literal["daily", "weekly", "monthly"] = "monthly"
    recipients: list[str] = Field(min_length=1, max_length=10)


class ScheduledReportSummary(TimestampedSchema):
    id: uuid.UUID
    kind: str
    cadence: str
    recipients: list[str]
    is_active: bool
    last_run_at: datetime | None = None


class ReportRun(BaseSchema):
    kind: str
    generated_at: datetime
    period_start: date
    period_end: date
    rows: list[dict[str, Any]] = Field(default_factory=list)
    totals: dict[str, int] = Field(default_factory=dict)


class ExportRequest(RequestSchema):
    kind: ReportKind
    format: Literal["csv", "json"] = "csv"
    start: date | None = None
    end: date | None = None


class PartnerSummary(BaseSchema):
    tenant_id: uuid.UUID
    subdomain: str
    status: str
    active_subscriptions: int = Field(default=0, ge=0)
    revenue_minor: int = Field(default=0, ge=0)
    outstanding_minor: int = Field(default=0, ge=0)
