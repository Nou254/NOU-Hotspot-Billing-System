"""Schemas: statutory and regulator filings.

A filing requirement names what the Communications Authority expects, over which
period and in which format; a filing record is the immutable artefact that was
submitted, kept for the retention window even after the tenant is archived.

Specification: Chapter 15.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import Field

from nou.schemas.common import BaseSchema, RequestSchema, TimestampedSchema

FilingStatus = Literal["pending", "submitted", "accepted", "rejected", "overdue"]


class FilingRequirement(BaseSchema):
    id: uuid.UUID
    code: str
    title: str
    authority: str
    cadence: Literal["monthly", "quarterly", "annual"]
    format: str
    due_day: int | None = Field(default=None, ge=1, le=31)


class FilingCreate(RequestSchema):
    requirement_code: str = Field(min_length=2, max_length=40)
    period_start: date
    period_end: date
    note: str | None = Field(default=None, max_length=1000)


class FilingSummary(TimestampedSchema):
    id: uuid.UUID
    tenant_id: uuid.UUID
    requirement_code: str
    period_start: date
    period_end: date
    status: str
    due_on: date | None = None
    submitted_at: datetime | None = None
    accepted_at: datetime | None = None
    reference: str | None = None
    note: str | None = None


class FilingSubmission(RequestSchema):
    reference: str = Field(min_length=2, max_length=80)
    submitted_at: datetime | None = None
    note: str | None = Field(default=None, max_length=1000)


class FilingStatusUpdate(RequestSchema):
    status: FilingStatus
    note: str | None = Field(default=None, max_length=1000)


class FilingSchedule(BaseSchema):
    requirement_code: str
    title: str
    due_on: date
    status: str


class FilingCalendar(BaseSchema):
    tenant: str
    items: list[FilingSchedule]
    overdue: int = Field(default=0, ge=0)
