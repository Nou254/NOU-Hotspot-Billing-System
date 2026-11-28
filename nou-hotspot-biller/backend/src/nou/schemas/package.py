"""Schemas: packages and immutable package versions.

A package is the sellable identity; a version is what a subscriber buys and is
immutable once a subscription references it (Chapter 10 §10.3). Prices are
integer minor units.

Specification: Chapter 10, Chapter 22.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import Field, model_validator

from nou.schemas.common import BaseSchema, RequestSchema, TimestampedSchema


class PackageVersionCreate(RequestSchema):
    price_minor: int = Field(ge=1, le=100_000_000_00)
    billing_period_months: int = Field(default=1, ge=1, le=12)
    speed_down_kbps: int = Field(ge=64, le=1_000_000)
    speed_up_kbps: int = Field(ge=64, le=1_000_000)
    device_limit: int = Field(default=1, ge=1, le=50)
    grace_hours: int = Field(default=0, ge=0, le=720)
    data_cap_mb: int | None = Field(default=None, ge=0)
    fair_use_policy: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def _sane_speeds(self) -> "PackageVersionCreate":
        if self.speed_down_kbps < 64:
            raise ValueError("download speed must be at least 64 kbps")
        return self


class PackageCreate(RequestSchema):
    code: str = Field(min_length=2, max_length=40, pattern="^[a-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    version: PackageVersionCreate


class PackageUpdate(RequestSchema):
    name: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None


class PackageVersionSummary(TimestampedSchema):
    id: uuid.UUID
    package_id: uuid.UUID
    version: str
    name: str | None = None
    price_minor: int = Field(ge=0)
    billing_period_months: int
    speed_down_kbps: int
    speed_up_kbps: int
    device_limit: int
    grace_hours: int = 0
    data_cap_mb: int | None = None
    effective_from: datetime | None = None
    locked_at: datetime | None = None


class PackageSummary(BaseSchema):
    id: uuid.UUID
    code: str
    name: str
    description: str | None = None
    is_active: bool
    version_id: uuid.UUID | None = None
    price_minor: int | None = None
    speed_down_kbps: int | None = None
    device_limit: int | None = None
    grace_hours: int | None = None


class PackageList(BaseSchema):
    items: list[PackageSummary]
    count: int = Field(ge=0)


class CatalogueItem(BaseSchema):
    """One row of the captive portal's package picker."""

    id: uuid.UUID
    code: str
    version_id: uuid.UUID
    name: str
    price_minor: int = Field(ge=0)
    billing_period_months: int
    speed_down_kbps: int
    device_limit: int
    data_cap_mb: int | None = None


class Catalogue(BaseSchema):
    tenant: str
    items: list[CatalogueItem]
    currency: Literal["KES"] = "KES"


class EffectivePackage(BaseSchema):
    """The package terms a subscription is actually entitled to."""

    package_id: uuid.UUID

    subscription_id: uuid.UUID
    package_name: str
    version_id: uuid.UUID
    price_minor: int
    speed_down_kbps: int
    speed_up_kbps: int
    device_limit: int
    grace_hours: int
    period_end: datetime | None = None
