"""Schemas: sites, zones, routers, enrolment and provisioning commands.

The router agent talks to the platform only through signed commands; the
platform never dials a router. Every command carries a version so an out-of-order
delivery cannot resurrect stale state.

Specification: Chapter 7, Chapter 16.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from nou.schemas.common import BaseSchema, RequestSchema, TimestampedSchema

RouterStatus = Literal["pending", "online", "offline", "degraded", "retired"]
CommandType = Literal["activate", "suspend", "resume", "terminate", "sync", "reboot"]


class SiteCreate(RequestSchema):
    name: str = Field(min_length=2, max_length=120)
    zone_id: uuid.UUID | None = None
    address: str | None = Field(default=None, max_length=250)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class SiteSummary(TimestampedSchema):
    id: uuid.UUID
    zone_id: uuid.UUID | None = None
    name: str
    address: str | None = None
    is_active: bool = True
    router_count: int = Field(default=0, ge=0)


class ZoneCreate(RequestSchema):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=500)


class ZoneSummary(TimestampedSchema):
    id: uuid.UUID
    name: str
    description: str | None = None
    is_active: bool = True
    subscriber_count: int = Field(default=0, ge=0)


class RouterRegistration(RequestSchema):
    name: str = Field(min_length=2, max_length=120)
    serial_number: str = Field(min_length=4, max_length=80)
    site_id: uuid.UUID | None = None
    model: str | None = Field(default=None, max_length=80)
    zone_ids: list[uuid.UUID] = Field(default_factory=list)


class RouterSummary(TimestampedSchema):
    id: uuid.UUID
    name: str
    serial_number: str
    status: str
    firmware_version: str | None = None
    last_seen_at: datetime | None = None
    site_name: str | None = None


class RouterDetail(RouterSummary):
    model: str | None = None
    mac_address: str | None = None
    agent_version: str | None = None
    wan_ip: str | None = None
    tunnel_ip: str | None = None
    site_id: uuid.UUID | None = None


class RouterStatusUpdate(RequestSchema):
    status: RouterStatus


class EnrollmentTokenIssued(BaseSchema):
    token: str
    expires_at: datetime
    router_id: uuid.UUID


class RouterEnrollment(RequestSchema):
    token: str = Field(min_length=8, max_length=200)
    serial_number: str = Field(min_length=4, max_length=80)
    public_key: str = Field(min_length=20, max_length=200)
    firmware_version: str | None = Field(default=None, max_length=40)


class RouterEnrolled(BaseSchema):
    router_id: uuid.UUID
    tunnel_ip: str
    server_public_key: str
    allowed_ips: list[str]


class CommandCreate(RequestSchema):
    subscription_id: uuid.UUID
    router_id: uuid.UUID
    command_type: CommandType
    payload: dict[str, Any] = Field(default_factory=dict)


class CommandSummary(TimestampedSchema):
    id: uuid.UUID
    subscription_id: uuid.UUID | None = None
    router_id: uuid.UUID
    command_type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    status: str
    attempts: int = Field(default=0, ge=0)
    max_attempts: int = Field(default=5, ge=1)
    idempotency_key: str | None = None
    dispatched_at: datetime | None = None
    applied_at: datetime | None = None
    expires_at: datetime | None = None
    last_error: str | None = None


class CommandAck(RequestSchema):
    status: Literal["applied", "failed", "rejected"]
    applied_version: str | None = None
    error: str | None = Field(default=None, max_length=500)


class RouterHealthSample(BaseSchema):
    router_id: uuid.UUID
    status: str
    latency_ms: int | None = Field(default=None, ge=0)
    uptime_seconds: int | None = Field(default=None, ge=0)
    checked_at: datetime


class TunnelStatus(BaseSchema):
    router_id: uuid.UUID
    connected: bool
    handshake_at: datetime | None = None
    bytes_received: int = Field(default=0, ge=0)
    bytes_sent: int = Field(default=0, ge=0)


class WalledGardenEntry(RequestSchema):
    host: str = Field(min_length=3, max_length=250)
    purpose: Literal["payment", "portal", "support"] = "payment"


class DispatchResult(BaseSchema):
    dispatched: int = Field(default=0, ge=0)
    skipped: int = Field(default=0, ge=0)
    failed: int = Field(default=0, ge=0)
