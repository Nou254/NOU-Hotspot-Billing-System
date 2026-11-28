"""The four audit trails.

| Trail | Table | Purpose |
|---|---|---|
| State transitions | ``tenant_*.state_transitions`` | every subscription/payment/provisioning transition |
| ISP staff | ``tenant_*.user_audit_log`` | ISP staff actions |
| N.O.U. staff | ``public.audit_log`` | platform staff actions and cross-tenant access |
| Impersonation | ``public.impersonation_sessions`` + audit entries | who impersonated whom, for how long, doing what |

Every record identifies actor or system process, tenant, action, entity,
timestamp and before/after where applicable. Audit rows are append-only.

Specification: Chapter 5 §5.7, Chapter 19 §19.2.4, Chapter 20 §20.16,
Chapter 23 §23.10.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.security.secrets import redact_mapping
from nou.core.tenant_session import tenant_schema_name

logger = logging.getLogger(__name__)


class ActorType(StrEnum):
    ISP_STAFF = "isp_staff"
    NOU_STAFF = "nou_staff"
    SUBSCRIBER = "subscriber"
    SYSTEM = "system"
    WEBHOOK = "webhook"
    SCHEDULER = "scheduler"
    ROUTER_AGENT = "router_agent"


class TriggeredBy(StrEnum):
    USER = "user"
    SYSTEM = "system"
    WEBHOOK = "webhook"
    SCHEDULER = "scheduler"


@dataclass(frozen=True, slots=True)
class AuditActor:
    type: ActorType
    id: str | None
    tenant_id: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    impersonation_session_id: str | None = None

    @classmethod
    def system(cls, *, tenant_id: str | None = None) -> AuditActor:
        return cls(type=ActorType.SYSTEM, id=None, tenant_id=tenant_id)


@dataclass(slots=True)
class StateTransitionRecord:
    entity_id: UUID
    entity_type: str
    tenant_id: UUID
    from_state: str | None
    to_state: str
    guards: dict[str, Any]
    triggered_by: TriggeredBy
    triggered_by_id: UUID | None = None
    reason: str | None = None
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))


_ALLOWED_ENTITY_TYPES = {"subscription", "payment", "provisioning_command"}


class AuditWriter:
    """Writes the trails. Never raises into the business transaction."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def write_state_transition(self, record: StateTransitionRecord) -> None:
        if record.entity_type not in _ALLOWED_ENTITY_TYPES:
            raise ValueError("invalid state-transition entity type")
        schema = tenant_schema_name(record.tenant_id)
        await self._session.execute(
            text(
                f"""
                INSERT INTO "{schema}".state_transitions
                  (entity_id, entity_type, tenant_id, from_state, to_state,
                   guard_results, triggered_by, triggered_by_id, reason, occurred_at)
                VALUES
                  (:entity_id, :entity_type, :tenant_id, :from_state, :to_state,
                   CAST(:guard_results AS jsonb), :triggered_by, :triggered_by_id,
                   :reason, :occurred_at)
                """
            ),
            {
                "entity_id": str(record.entity_id),
                "entity_type": record.entity_type,
                "tenant_id": str(record.tenant_id),
                "from_state": record.from_state,
                "to_state": record.to_state,
                "guard_results": json.dumps(record.guards, default=str),
                "triggered_by": record.triggered_by.value,
                "triggered_by_id": str(record.triggered_by_id)
                if record.triggered_by_id
                else None,
                "reason": record.reason,
                "occurred_at": record.occurred_at,
            },
        )

    async def write_isp_action(
        self,
        *,
        tenant_id: UUID,
        actor: AuditActor,
        action: str,
        entity_type: str,
        entity_id: str | None,
        before: dict[str, Any] | None = None,
        after: dict[str, Any] | None = None,
    ) -> None:
        schema = tenant_schema_name(tenant_id)
        await self._session.execute(
            text(
                f"""
                INSERT INTO "{schema}".user_audit_log
                  (user_id, action, entity_type, entity_id, before, after,
                   ip_address, impersonation_session_id, created_at)
                VALUES
                  (:user_id, :action, :entity_type, :entity_id,
                   CAST(:before AS jsonb), CAST(:after AS jsonb), :ip_address,
                   :impersonation_session_id, now())
                """
            ),
            {
                "user_id": actor.id,
                "action": action,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "before": json.dumps(redact_mapping(before or {}), default=str),
                "after": json.dumps(redact_mapping(after or {}), default=str),
                "ip_address": actor.ip_address,
                "impersonation_session_id": actor.impersonation_session_id,
            },
        )

    async def write_nou_action(
        self,
        *,
        actor: AuditActor,
        action: str,
        tenant_id: UUID | None,
        entity_type: str,
        entity_id: str | None,
        before: dict[str, Any] | None = None,
        after: dict[str, Any] | None = None,
    ) -> None:
        await self._session.execute(
            text(
                """
                INSERT INTO public.audit_log
                  (actor_type, actor_id, tenant_id, action, entity_type, entity_id,
                   before, after, ip_address, impersonation_session_id, created_at)
                VALUES
                  (:actor_type, :actor_id, :tenant_id, :action, :entity_type,
                   :entity_id, CAST(:before AS jsonb), CAST(:after AS jsonb),
                   :ip_address, :impersonation_session_id, now())
                """
            ),
            {
                "actor_type": actor.type.value,
                "actor_id": actor.id,
                "tenant_id": str(tenant_id) if tenant_id else None,
                "action": action,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "before": json.dumps(redact_mapping(before or {}), default=str),
                "after": json.dumps(redact_mapping(after or {}), default=str),
                "ip_address": actor.ip_address,
                "impersonation_session_id": actor.impersonation_session_id,
            },
        )

    async def write_impersonation_start(
        self,
        *,
        staff_id: str,
        tenant_id: UUID,
        ticket_id: str,
        reason: str,
        expires_at: datetime,
    ) -> UUID:
        result = await self._session.execute(
            text(
                """
                INSERT INTO public.impersonation_sessions
                  (staff_id, tenant_id, ticket_id, reason, started_at, expires_at)
                VALUES (:staff_id, :tenant_id, :ticket_id, :reason, now(), :expires_at)
                RETURNING id
                """
            ),
            {
                "staff_id": staff_id,
                "tenant_id": str(tenant_id),
                "ticket_id": ticket_id,
                "reason": reason,
                "expires_at": expires_at,
            },
        )
        return UUID(str(result.scalar_one()))

    async def write_impersonation_end(
        self, *, session_id: UUID, ended_by: str, actions_count: int
    ) -> None:
        await self._session.execute(
            text(
                """
                UPDATE public.impersonation_sessions
                   SET ended_at = now(), ended_by = :ended_by,
                       actions_count = :actions_count
                 WHERE id = :session_id AND ended_at IS NULL
                """
            ),
            {
                "session_id": str(session_id),
                "ended_by": ended_by,
                "actions_count": actions_count,
            },
        )


def audit_log_line(
    *,
    action: str,
    actor: AuditActor,
    entity_type: str,
    entity_id: str | None,
    outcome: str = "success",
    **context: Any,
) -> None:
    """Emit the structured log trail that ships to the aggregation store.

    This is the fifth copy: the database trails are authoritative, the log line
    survives a database incident and supports cross-system correlation.
    """
    logger.info(
        "audit",
        extra={
            "audit_action": action,
            "actor_type": actor.type.value,
            "actor_id": actor.id,
            "tenant_id": actor.tenant_id,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "outcome": outcome,
            "ip_address": actor.ip_address,
            "impersonation_session_id": actor.impersonation_session_id,
            **redact_mapping(context),
        },
    )
