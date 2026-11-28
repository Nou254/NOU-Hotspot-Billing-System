"""Schemas: inbound webhooks, deliveries and the router agent sync envelope.

A webhook body is parsed only after its signature has been checked by the
provider adapter; these models describe what the platform does once it trusts the
payload.

Specification: Chapter 11 §11.6, Chapter 16 §16.5.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from nou.schemas.common import BaseSchema, RequestSchema


class PaymentCallbackEnvelope(BaseSchema):
    provider: str
    provider_txn_id: str
    status: Literal["succeeded", "failed", "cancelled", "pending"]
    amount_minor: int | None = None
    msisdn: str | None = None
    account_reference: str | None = None
    raw: dict[str, Any] = Field(default_factory=dict)


class CallbackAccepted(BaseSchema):
    accepted: bool = True
    payment_id: uuid.UUID | None = None
    duplicate: bool = False


class WebhookDeliverySummary(BaseSchema):
    id: uuid.UUID
    event: str
    endpoint: str
    status: str
    attempts: int = Field(default=0, ge=0)
    response_status: int | None = None
    next_attempt_at: datetime | None = None
    delivered_at: datetime | None = None


class WebhookEndpointCreate(RequestSchema):
    url: str = Field(min_length=8, max_length=500)
    events: list[str] = Field(min_length=1, max_length=30)
    secret: str | None = Field(default=None, min_length=16, max_length=200)


class AgentSyncRequest(RequestSchema):
    router_id: uuid.UUID
    firmware_version: str | None = Field(default=None, max_length=40)
    uptime_seconds: int | None = Field(default=None, ge=0)
    applied_commands: list[uuid.UUID] = Field(default_factory=list)
    health: dict[str, Any] = Field(default_factory=dict)


class AgentCommand(BaseSchema):
    id: uuid.UUID
    command_type: str
    payload: dict[str, Any]
    version: str | None = None
    issued_at: datetime | None = None


class AgentSyncResponse(BaseSchema):
    server_time: datetime
    commands: list[AgentCommand] = Field(default_factory=list)
    walled_garden: list[str] = Field(default_factory=list)
    suspend_all: bool = False


class DeliveryReceiptCallback(RequestSchema):
    provider_message_id: str = Field(min_length=4, max_length=120)
    status: Literal["delivered", "failed", "rejected", "expired"]
    reason: str | None = Field(default=None, max_length=250)
