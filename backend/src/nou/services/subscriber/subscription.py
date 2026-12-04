"""Subscription state, transitions and periods.

The state machine is closed: only the transitions named in :data:`ALLOWED` are
accepted, and every accepted transition writes ``state_transitions`` and, where
access changes, a provisioning command.

Specification: Chapter 9 §9.4-9.6.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.adapters.provisioning import CommandType
from nou.core.errors import ErrorCode, NouError
from nou.services import payments, provisioning
from nou.utils.time import add_months, utc_now

ALLOWED: dict[str, frozenset[str]] = {
    "pending_payment": frozenset({"active", "ended"}),
    "active": frozenset({"grace", "suspended", "ended"}),
    "grace": frozenset({"active", "suspended", "ended"}),
    "suspended": frozenset({"active", "ended"}),
    "ended": frozenset(),
}


async def record_transition(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    subscription_id: uuid.UUID,
    from_state: str | None,
    to_state: str,
    triggered_by: str,
    reason: str,
    guards: dict[str, Any] | None = None,
    triggered_by_id: uuid.UUID | None = None,
) -> None:
    await session.execute(
        text(
            "INSERT INTO state_transitions "
            "(id, entity_id, entity_type, tenant_id, from_state, to_state, guard_results, "
            "triggered_by, triggered_by_id, reason, occurred_at) "
            "VALUES (:id, :entity_id, 'subscription', :tenant_id, :from_state, :to_state, "
            "CAST(:guards AS jsonb), :triggered_by, :by_id, :reason, now())"
        ),
        {
            "id": str(uuid.uuid4()),
            "entity_id": str(subscription_id),
            "tenant_id": str(tenant_id),
            "from_state": from_state,
            "to_state": to_state,
            "guards": json.dumps(guards or {}, default=str),
            "triggered_by": triggered_by,
            "by_id": str(triggered_by_id) if triggered_by_id else None,
            "reason": reason,
        },
    )


async def get(session: AsyncSession, subscription_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                """
                SELECT s.*, sub.msisdn, sub.name AS subscriber_name,
                       p.name AS package_name, v.price_minor, v.speed_down_kbps,
                       v.speed_up_kbps, v.device_limit, v.grace_hours,
                       v.billing_period_months
                  FROM subscriptions s
                  JOIN subscribers sub ON sub.id = s.subscriber_id
                  JOIN package_versions v ON v.id = s.package_version_id
                  JOIN packages p ON p.id = v.package_id
                 WHERE s.id = :id
                """
            ),
            {"id": str(subscription_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Subscription not found.")
    return dict(row)


async def current_for_subscriber(
    session: AsyncSession, subscriber_id: uuid.UUID
) -> dict[str, Any] | None:
    row = (
        await session.execute(
            text(
                """
                SELECT s.id, s.state, s.current_period_start, s.current_period_end,
                       s.grace_ends_at, s.auto_renew, s.package_version_id,
                       p.name AS package_name, v.price_minor, v.speed_down_kbps,
                       v.device_limit
                  FROM subscriptions s
                  JOIN package_versions v ON v.id = s.package_version_id
                  JOIN packages p ON p.id = v.package_id
                 WHERE s.subscriber_id = :id
                 ORDER BY s.created_at DESC LIMIT 1
                """
            ),
            {"id": str(subscriber_id)},
        )
    ).mappings().first()
    return dict(row) if row else None


async def activate(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    subscription_id: uuid.UUID,
    package_version_id: uuid.UUID,
    triggered_by: str = "payment",
) -> dict[str, Any]:
    return await payments.activate_subscription(
        session,
        tenant_id=tenant_id,
        subscription_id=subscription_id,
        package_version_id=package_version_id,
    )


async def change_state(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    subscription_id: uuid.UUID,
    to_state: str,
    reason: str,
    triggered_by: str = "isp_staff",
    triggered_by_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    current = await get(session, subscription_id)
    from_state = str(current["state"])
    if to_state not in ALLOWED.get(from_state, frozenset()):
        raise NouError(
            ErrorCode.INVALID_STATE_TRANSITION,
            detail=f"{from_state} cannot move to {to_state}.",
        )

    timestamp = utc_now()
    sets = ["state = :state", "updated_at = now()"]
    params: dict[str, Any] = {"id": str(subscription_id), "state": to_state}
    if to_state == "suspended":
        sets.append("suspended_at = :now")
        params["now"] = timestamp
    if to_state == "ended":
        sets.extend(["ended_at = :now", "ended_reason = :reason"])
        params["now"] = timestamp
        params["reason"] = reason
    # ``sets`` contains only constant SQL fragments chosen by state.
    await session.execute(
        text(f"UPDATE subscriptions SET {', '.join(sets)} WHERE id = :id"), params  # noqa: S608
    )
    await record_transition(
        session,
        tenant_id=tenant_id,
        subscription_id=subscription_id,
        from_state=from_state,
        to_state=to_state,
        triggered_by=triggered_by,
        reason=reason,
        triggered_by_id=triggered_by_id,
    )

    command = {
        "active": CommandType.ACTIVATE,
        "grace": CommandType.SUSPEND,
        "suspended": CommandType.SUSPEND,
        "ended": CommandType.TERMINATE,
    }.get(to_state)
    if command is not None and current["router_id"]:
        command_id = await provisioning.queue_command(
            session,
            subscription_id=subscription_id,
            router_id=uuid.UUID(str(current["router_id"])),
            command_type=command,
            payload={"reason": reason, "state": to_state},
            version=f"{to_state}-{timestamp.isoformat()}",
        )
        await provisioning.dispatch(session, command_id=command_id, tenant_id=tenant_id)

    return {"subscription_id": str(subscription_id), "state": to_state, "from_state": from_state}


async def extend_period(
    session: AsyncSession, *, subscription_id: uuid.UUID, months: int | None = None
) -> dict[str, Any]:
    subscription = await get(session, subscription_id)
    start = subscription["current_period_end"] or utc_now()
    if start < utc_now():
        start = utc_now()
    end = add_months(start, months or int(subscription["billing_period_months"]))
    await session.execute(
        text(
            "UPDATE subscriptions SET current_period_end = :end, next_reminder_at = :reminder, "
            "updated_at = now() WHERE id = :id"
        ),
        {"id": str(subscription_id), "end": end, "reminder": end - timedelta(days=3)},
    )
    return {"subscription_id": str(subscription_id), "current_period_end": end.isoformat()}


async def set_auto_renew(
    session: AsyncSession, *, subscription_id: uuid.UUID, auto_renew: bool
) -> dict[str, Any]:
    result = await session.execute(
        text(
            "UPDATE subscriptions SET auto_renew = :auto, updated_at = now() WHERE id = :id"
        ),
        {"id": str(subscription_id), "auto": auto_renew},
    )
    if not result.rowcount:
        raise NouError(ErrorCode.NOT_FOUND, detail="Subscription not found.")
    return {"subscription_id": str(subscription_id), "auto_renew": auto_renew}


async def transitions(
    session: AsyncSession, subscription_id: uuid.UUID, *, limit: int = 50
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, from_state, to_state, triggered_by, reason, guard_results, occurred_at "
                "FROM state_transitions WHERE entity_type = 'subscription' AND entity_id = :id "
                "ORDER BY occurred_at DESC LIMIT :limit"
            ),
            {"id": str(subscription_id), "limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


def next_period_end(start: datetime, months: int) -> datetime:
    return add_months(start, months)
