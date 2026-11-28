"""Schemas: audit trails and support impersonation.

The audit log is append-only. Impersonation is itself audited, bounded in time and
never grants a N.O.U. principal an ISP role for the purposes of role checks.

Specification: Chapter 22 §22.4.3, §22.9.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import Field

from nou.schemas.common import BaseSchema, RequestSchema


class AuditEntry(BaseSchema):
    id: uuid.UUID
    user_id: uuid.UUID | None = None
    action: str
    entity_type: str | None = None
    entity_id: uuid.UUID | None = None
    before: dict[str, Any] | None = None
    after: dict[str, Any] | None = None
    ip_address: str | None = None
    created_at: datetime


class AuditQuery(RequestSchema):
    action: str | None = Field(default=None, max_length=80)
    entity_type: str | None = Field(default=None, max_length=60)
    entity_id: uuid.UUID | None = None
    since: date | None = None
    limit: int = Field(default=100, ge=1, le=500)


class AuditCollection(BaseSchema):
    items: list[AuditEntry]
    count: int = Field(ge=0)


class ImpersonationStart(RequestSchema):
    tenant_id: uuid.UUID
    user_id: uuid.UUID
    reason: str = Field(min_length=5, max_length=250)


class ImpersonationSessionSummary(BaseSchema):
    id: uuid.UUID
    tenant_id: uuid.UUID
    user_id: uuid.UUID
    staff_id: uuid.UUID
    reason: str
    started_at: datetime
    expires_at: datetime
    ended_at: datetime | None = None


class ImpersonationToken(BaseSchema):
    session: ImpersonationSessionSummary
    access_token: str
    token_type: str = "bearer"


class StateTransitionEntry(BaseSchema):
    id: uuid.UUID
    entity_id: uuid.UUID
    entity_type: str
    from_state: str | None = None
    to_state: str
    triggered_by: str
    reason: str | None = None
    occurred_at: datetime
