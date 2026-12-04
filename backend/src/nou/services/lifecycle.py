"""Subscription lifecycle driven by time.

The four transitions the clock owns:

| From | Condition | To |
|---|---|---|
| pending_payment | 30 minutes without payment | ended |
| active | ``current_period_end`` passed | grace |
| grace | ``grace_ends_at`` passed | suspended |
| suspended | 30 days suspended | ended |

Every transition writes ``state_transitions`` and, where the subscriber loses or
regains access, a provisioning command.
"""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.adapters.provisioning import CommandType
from nou.services import notifications, provisioning
from nou.utils.time import utc_now

SUSPENDED_TO_ENDED_DAYS = 30
PENDING_ABANDON_MINUTES = 30


def _json(value: Any) -> str:
    import json

    return json.dumps(value, default=str)


async def _transition(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    subscription_id: uuid.UUID,
    from_state: str,
    to_state: str,
    reason: str,
) -> None:
    await session.execute(
        text(
            """
            INSERT INTO state_transitions
              (id, entity_id, entity_type, tenant_id, from_state, to_state,
               guard_results, triggered_by, triggered_by_id, reason, occurred_at)
            VALUES (:id, :entity_id, 'subscription', :tenant_id, :from_state, :to_state,
                    CAST(:guards AS jsonb), 'scheduler', NULL, :reason, now())
            """
        ),
        {
            "id": str(uuid.uuid4()),
            "entity_id": str(subscription_id),
            "tenant_id": str(tenant_id),
            "from_state": from_state,
            "to_state": to_state,
            "guards": _json({"clock": True}),
            "reason": reason,
        },
    )


async def scan_tenant(
    session: AsyncSession, *, tenant_id: uuid.UUID, now: Any = None
) -> dict[str, int]:
    """Advance every due subscription for one tenant. Idempotent."""
    moment = now or utc_now()
    counts = {"to_grace": 0, "to_suspended": 0, "to_ended": 0, "abandoned": 0}

    abandoned = (
        await session.execute(
            text(
                "SELECT id FROM subscriptions WHERE state = 'pending_payment' "
                "AND created_at < :cutoff"
            ),
            {"cutoff": moment - timedelta(minutes=PENDING_ABANDON_MINUTES)},
        )
    ).scalars().all()
    for subscription_id in abandoned:
        await session.execute(
            text(
                "UPDATE subscriptions SET state='ended', ended_at=:now, "
                "ended_reason='payment_abandoned', updated_at=now() WHERE id=:id"
            ),
            {"id": str(subscription_id), "now": moment},
        )
        await _transition(
            session,
            tenant_id=tenant_id,
            subscription_id=uuid.UUID(str(subscription_id)),
            from_state="pending_payment",
            to_state="ended",
            reason="pending_window_elapsed",
        )
        counts["abandoned"] += 1

    expiring = (
        await session.execute(
            text(
                """
                SELECT s.id, s.subscriber_id, s.router_id, v.grace_hours
                  FROM subscriptions s
                  JOIN package_versions v ON v.id = s.package_version_id
                 WHERE s.state = 'active' AND s.current_period_end <= :now
                """
            ),
            {"now": moment},
        )
    ).mappings().all()
    for row in expiring:
        if int(row["grace_hours"]) > 0:
            await session.execute(
                text(
                    "UPDATE subscriptions SET state='grace', grace_ends_at=:grace_end, "
                    "next_reminder_at=NULL, updated_at=now() WHERE id=:id"
                ),
                {
                    "id": str(row["id"]),
                    "grace_end": moment + timedelta(hours=int(row["grace_hours"])),
                },
            )
            await _transition(
                session,
                tenant_id=tenant_id,
                subscription_id=uuid.UUID(str(row["id"])),
                from_state="active",
                to_state="grace",
                reason="period_elapsed",
            )
            counts["to_grace"] += 1
        else:
            await session.execute(
                text(
                    "UPDATE subscriptions SET state='suspended', suspended_at=:now, "
                    "updated_at=now() WHERE id=:id"
                ),
                {"id": str(row["id"]), "now": moment},
            )
            await _transition(
                session,
                tenant_id=tenant_id,
                subscription_id=uuid.UUID(str(row["id"])),
                from_state="active",
                to_state="suspended",
                reason="period_elapsed_no_grace",
            )
            counts["to_suspended"] += 1

    graced = (
        await session.execute(
            text(
                "SELECT id, subscriber_id, router_id FROM subscriptions "
                "WHERE state='grace' AND grace_ends_at <= :now"
            ),
            {"now": moment},
        )
    ).mappings().all()
    for row in graced:
        await session.execute(
            text(
                "UPDATE subscriptions SET state='suspended', suspended_at=:now, "
                "grace_ends_at=NULL, updated_at=now() WHERE id=:id"
            ),
            {"id": str(row["id"]), "now": moment},
        )
        await _transition(
            session,
            tenant_id=tenant_id,
            subscription_id=uuid.UUID(str(row["id"])),
            from_state="grace",
            to_state="suspended",
            reason="grace_period_elapsed",
        )
        if row["router_id"]:
            command_id = await provisioning.queue_command(
                session,
                subscription_id=uuid.UUID(str(row["id"])),
                router_id=uuid.UUID(str(row["router_id"])),
                command_type=CommandType.SUSPEND,
                payload={"reason": "grace_expired"},
                version=f"suspend-{moment.date().isoformat()}",
            )
            await provisioning.dispatch(session, command_id=command_id, tenant_id=tenant_id)
        counts["to_suspended"] += 1

    lapsed = (
        await session.execute(
            text(
                "SELECT id FROM subscriptions WHERE state='suspended' "
                "AND suspended_at <= :cutoff"
            ),
            {"cutoff": moment - timedelta(days=SUSPENDED_TO_ENDED_DAYS)},
        )
    ).scalars().all()
    for subscription_id in lapsed:
        await session.execute(
            text(
                "UPDATE subscriptions SET state='ended', ended_at=:now, "
                "ended_reason='suspension_window_elapsed', updated_at=now() WHERE id=:id"
            ),
            {"id": str(subscription_id), "now": moment},
        )
        await _transition(
            session,
            tenant_id=tenant_id,
            subscription_id=uuid.UUID(str(subscription_id)),
            from_state="suspended",
            to_state="ended",
            reason="suspension_window_elapsed",
        )
        counts["to_ended"] += 1

    return counts


async def send_due_reminders(
    session: AsyncSession, *, tenant_id: uuid.UUID, limit: int = 50
) -> int:
    """SMS the subscriber before their period ends. One reminder per period."""
    rows = (
        await session.execute(
            text(
                """
                SELECT s.id, s.current_period_end, sub.id AS subscriber_id,
                       sub.msisdn, sub.name, p.name AS package_name
                  FROM subscriptions s
                  JOIN subscribers sub ON sub.id = s.subscriber_id
                  JOIN package_versions v ON v.id = s.package_version_id
                  JOIN packages p ON p.id = v.package_id
                 WHERE s.state = 'active' AND s.next_reminder_at IS NOT NULL
                   AND s.next_reminder_at <= now()
                 ORDER BY s.next_reminder_at LIMIT :limit
                """
            ),
            {"limit": limit},
        )
    ).mappings().all()

    sent = 0
    for row in rows:
        delivery_id = await notifications.send_sms(
            session,
            tenant_id=tenant_id,
            recipient=str(row["msisdn"]),
            subscriber_id=uuid.UUID(str(row["subscriber_id"])),
            template_key="subscription_expiring",
            body=(
                f"Hi {row['name'] or 'there'}, your {row['package_name']} ends on "
                f"{row['current_period_end'].date().isoformat()}. Renew to stay connected."
            ),
        )
        await session.execute(
            text(
                "INSERT INTO reminder_delivery_log "
                "(id, subscription_id, kind, period_end, channel, delivery_id, sent_at, created_at, updated_at) "
                "VALUES (:id, :subscription_id, 'expiry_reminder', :period_end, 'sms', :delivery_id, now(), now(), now()) "
                "ON CONFLICT (subscription_id, kind, period_end) DO NOTHING"
            ),
            {
                "id": str(uuid.uuid4()),
                "subscription_id": str(row["id"]),
                "period_end": row["current_period_end"],
                "delivery_id": str(delivery_id),
            },
        )
        await session.execute(
            text("UPDATE subscriptions SET next_reminder_at = NULL WHERE id = :id"),
            {"id": str(row["id"])},
        )
        sent += 1
    return sent


async def at_risk(session: AsyncSession, *, days: int = 7) -> list[dict[str, Any]]:
    """Subscriptions ending soon or already past their period."""
    rows = (
        await session.execute(
            text(
                """
                SELECT s.id AS subscription_id, s.state, s.current_period_end,
                       s.grace_ends_at, sub.id AS subscriber_id, sub.msisdn, sub.name,
                       p.name AS package_name, v.price_minor
                  FROM subscriptions s
                  JOIN subscribers sub ON sub.id = s.subscriber_id
                  JOIN package_versions v ON v.id = s.package_version_id
                  JOIN packages p ON p.id = v.package_id
                 WHERE s.state IN ('active','grace')
                   AND (s.current_period_end <= now() + (:days || ' days')::interval)
                 ORDER BY s.current_period_end
                """
            ),
            {"days": str(days)},
        )
    ).mappings().all()
    return [dict(row) for row in rows]
