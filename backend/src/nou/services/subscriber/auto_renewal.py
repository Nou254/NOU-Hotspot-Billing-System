"""Automatic renewal: charging a stored mandate before the period ends.

Renewals run a day early, never after expiry, so a slow provider does not leave a
paying subscriber offline. A failed charge disables auto-renew and leaves the
normal grace path to run.

Specification: Chapter 9 §9.8, Chapter 11 §11.8.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.services import payments
from nou.services.payment import mandate as mandate_service

logger = logging.getLogger(__name__)

LEAD_HOURS = 24


async def due(
    session: AsyncSession, *, tenant_id: uuid.UUID, limit: int = 25
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                """
                SELECT s.id AS subscription_id, s.package_version_id,
                       sub.id AS subscriber_id, sub.msisdn,
                       m.channel_id, m.id AS mandate_id
                  FROM subscriptions s
                  JOIN subscribers sub ON sub.id = s.subscriber_id
                  JOIN payment_mandates m ON m.subscriber_id = sub.id AND m.status = 'active'
                 WHERE s.auto_renew
                   AND s.state IN ('active','grace')
                   AND s.current_period_end <= now() + make_interval(hours => :lead)
                 ORDER BY s.current_period_end
                 LIMIT :limit
                """
            ),
            {"lead": LEAD_HOURS, "limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def charge(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    subscription_id: uuid.UUID,
    callback_url: str,
) -> dict[str, Any]:
    subscription = (
        await session.execute(
            text(
                "SELECT s.id, s.state, s.package_version_id, sub.msisdn "
                "FROM subscriptions s JOIN subscribers sub ON sub.id = s.subscriber_id "
                "WHERE s.id = :id"
            ),
            {"id": str(subscription_id)},
        )
    ).mappings().first()
    if subscription is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Subscription not found.")

    mandate = await mandate_service.active_for_subscription(session, subscription_id)
    if mandate is None:
        raise NouError(ErrorCode.PAYMENT_CHANNEL_UNVERIFIED, detail="No active mandate.")

    return await payments.initiate_payment(
        session,
        tenant_id=tenant_id,
        msisdn=str(subscription["msisdn"]),
        package_version_id=uuid.UUID(str(subscription["package_version_id"])),
        channel_id=uuid.UUID(str(mandate["channel_id"])),
        callback_url=callback_url,
    )


async def run(
    session: AsyncSession, *, tenant_id: uuid.UUID, callback_url: str, limit: int = 25
) -> dict[str, int]:
    counts = {"attempted": 0, "initiated": 0, "failed": 0}
    for row in await due(session, tenant_id=tenant_id, limit=limit):
        counts["attempted"] += 1
        try:
            await charge(
                session,
                tenant_id=tenant_id,
                subscription_id=uuid.UUID(str(row["subscription_id"])),
                callback_url=callback_url,
            )
            counts["initiated"] += 1
        except Exception as exc:  # a single bad mandate must not stop the sweep
            logger.warning("auto-renew failed for %s: %s", row["subscription_id"], exc)
            await session.execute(
                text(
                    "UPDATE subscriptions SET auto_renew = false, updated_at = now() "
                    "WHERE id = :id"
                ),
                {"id": str(row["subscription_id"])},
            )
            counts["failed"] += 1
    return counts


async def set_enabled(
    session: AsyncSession,
    *,
    subscription_id: uuid.UUID,
    enabled: bool,
    channel_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    if enabled:
        subscription = (
            await session.execute(
                text(
                    "SELECT s.subscriber_id, sub.msisdn FROM subscriptions s "
                    "JOIN subscribers sub ON sub.id = s.subscriber_id WHERE s.id = :id"
                ),
                {"id": str(subscription_id)},
            )
        ).mappings().first()
        if subscription is None:
            raise NouError(ErrorCode.NOT_FOUND, detail="Subscription not found.")
        if channel_id is not None:
            await mandate_service.create(
                session,
                subscriber_id=uuid.UUID(str(subscription["subscriber_id"])),
                channel_id=channel_id,
                msisdn=str(subscription["msisdn"]),
            )
    await session.execute(
        text("UPDATE subscriptions SET auto_renew = :enabled, updated_at = now() WHERE id = :id"),
        {"id": str(subscription_id), "enabled": enabled},
    )
    return {"subscription_id": str(subscription_id), "auto_renew": enabled}
