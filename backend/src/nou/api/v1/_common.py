"""Helpers shared by the v1 routers.

Keeping subscriber scoping and audit writes in one place means every new
endpoint enforces the same rule: a subscriber session can only ever address the
subscriber in its own claims, and staff writes leave an attributable audit row.

Specification: Chapter 22 §22.3, Chapter 23 §23.10.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.core.security.jwt import SessionClaims


def subscriber_id(principal: SessionClaims) -> uuid.UUID:
    """The subscriber a portal session belongs to.

    The subject is a UUID because only ``login_subscriber`` can mint this token
    kind; anything else is a forged or stale session and is rejected.
    """
    try:
        return uuid.UUID(principal.subject)
    except (TypeError, ValueError) as exc:
        raise NouError(ErrorCode.UNAUTHENTICATED) from exc


async def subscriber_row(session: AsyncSession, subject: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text("SELECT * FROM subscribers WHERE id = :id"), {"id": str(subject)}
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Subscriber not found.")
    return dict(row)


async def audit_tenant(
    session: AsyncSession,
    *,
    user_id: str | None,
    action: str,
    entity_type: str,
    entity_id: str | None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> None:
    """Append an ISP-side audit row inside the tenant schema."""
    await session.execute(
        text(
            "INSERT INTO user_audit_log "
            "(id, user_id, action, entity_type, entity_id, before, after, ip_address, created_at) "
            "VALUES (:id, :user_id, :action, :entity_type, :entity_id, "
            "CAST(:before AS jsonb), CAST(:after AS jsonb), :ip, now())"
        ),
        {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "action": action,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "before": json.dumps(before or {}, default=str),
            "after": json.dumps(after or {}, default=str),
            "ip": ip_address,
        },
    )


async def audit_platform(
    session: AsyncSession,
    *,
    actor_id: str | None,
    action: str,
    entity_type: str,
    entity_id: str | None,
    tenant_id: uuid.UUID | None = None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
) -> None:
    """Append a N.O.U. staff audit row in ``public.audit_log``."""
    await session.execute(
        text(
            "INSERT INTO public.audit_log "
            "(id, actor_type, actor_id, tenant_id, action, entity_type, entity_id, "
            "before, after, created_at) "
            "VALUES (:id, 'nou_staff', :actor_id, :tenant, :action, :entity_type, "
            ":entity_id, CAST(:before AS jsonb), CAST(:after AS jsonb), now())"
        ),
        {
            "id": str(uuid.uuid4()),
            "actor_id": actor_id,
            "tenant": str(tenant_id) if tenant_id else None,
            "action": action,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "before": json.dumps(before or {}, default=str),
            "after": json.dumps(after or {}, default=str),
        },
    )
