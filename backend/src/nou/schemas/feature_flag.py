"""Schemas: feature flags and per-tenant overrides.

A flag is off unless the platform enables it; a tenant override can only narrow
the platform value, never widen it beyond what the plan allows.

Specification: Chapter 22 §22.8.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import Field

from nou.schemas.common import BaseSchema, RequestSchema, TimestampedSchema


class FeatureFlagSummary(TimestampedSchema):
    id: uuid.UUID
    key: str
    description: str | None = None
    is_enabled: bool
    rollout_percentage: int = Field(default=0, ge=0, le=100)
    metadata: dict[str, Any] = Field(default_factory=dict)


class FeatureFlagUpdate(RequestSchema):
    is_enabled: bool | None = None
    rollout_percentage: int | None = Field(default=None, ge=0, le=100)
    description: str | None = Field(default=None, max_length=500)


class TenantOverride(RequestSchema):
    enabled: bool
    note: str | None = Field(default=None, max_length=250)


class EffectiveFlag(BaseSchema):
    key: str
    enabled: bool
    source: str


class FlagEvaluation(BaseSchema):
    tenant: str
    flags: list[EffectiveFlag]
    evaluated_at: datetime
