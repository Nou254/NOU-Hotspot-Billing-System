"""Dunning: asking again after a failed payment.

Retries are bounded and spaced, and stop the moment the subscriber pays. Each
attempt is a fresh initiation so a stale provider prompt can never be replayed.

Specification: Chapter 9 §9.9, Chapter 13 §13.6.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.services import notifications, payments

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
RETRY_WINDOW_HOURS = 6


async def candidates(
    session: AsyncSession, *, tenant_id: uuid.UUID, limit: int = 25
) -> list[dict[str, Any]]:
    """Subscriptions in grace whose last attempt failed and has cooled down."""
    rows = (
        await session.execute(
            text(
                """
                SELECT s.id AS subscription_id, s.package_version_id, s.grace_ends_at,
                       sub.id AS subscriber_id, sub.msisdn, sub.name,
                       p.name AS package_name,
                       COUNT(pt.id) FILTER (WHERE pt.status = 'failed') AS failures,
                       MAX(pt.initiated_at) AS last_attempt
                  FROM subscriptions s
                  JOIN subscribers sub ON sub.id = s.subscriber_id
                  JOIN package_versions v ON v.id = s.package_version_id
                  JOIN packages p ON p.id = v.package_id
                  LEFT JOIN payment_transactions pt
                    ON pt.subscription_id = s.id
                   AND pt.initiated_at > now() - make_interval(hours => :window)
                 WHERE s.state = 'grace'
                 GROUP BY s.id, s.package_version_id, s.grace_ends_at, sub.id,
                          sub.msisdn, sub.name, p.name
                HAVING COUNT(pt.id) FILTER (WHERE pt.status = 'failed') BETWEEN 1 AND :max_attempts
                   AND (MAX(pt.initiated_at) IS NULL
                        OR MAX(pt.initiated_at) < now() - make_interval(hours => 1))
                 ORDER BY s.grace_ends_at
                 LIMIT :limit
                """
            ),
            {"window": RETRY_WINDOW_HOURS, "max_attempts": MAX_ATTEMPTS, "limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def retry(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    subscription_id: uuid.UUID,
    callback_url: str,
) -> dict[str, Any] | None:
    row = (
        await session.execute(
            text(
                "SELECT s.id, s.package_version_id, sub.msisdn, sub.id AS subscriber_id "
                "FROM subscriptions s JOIN subscribers sub ON sub.id = s.subscriber_id "
                "WHERE s.id = :id AND s.state = 'grace'"
            ),
            {"id": str(subscription_id)},
        )
    ).mappings().first()
    if row is None:
        return None
    return await payments.initiate_payment(
        session,
        tenant_id=tenant_id,
        msisdn=str(row["msisdn"]),
        package_version_id=uuid.UUID(str(row["package_version_id"])),
        channel_id=None,
        callback_url=callback_url,
    )


async def run(
    session: AsyncSession, *, tenant_id: uuid.UUID, callback_url: str, limit: int = 25
) -> dict[str, int]:
    counts = {"attempted": 0, "initiated": 0, "failed": 0}
    for row in await candidates(session, tenant_id=tenant_id, limit=limit):
        counts["attempted"] += 1
        try:
            await retry(
                session,
                tenant_id=tenant_id,
                subscription_id=uuid.UUID(str(row["subscription_id"])),
                callback_url=callback_url,
            )
            counts["initiated"] += 1
        except Exception as exc:
            logger.warning("dunning retry failed for %s: %s", row["subscription_id"], exc)
            counts["failed"] += 1
    return counts


async def notify_final(session: AsyncSession, *, tenant_id: uuid.UUID, subscription_id: uuid.UUID) -> bool:
    """Tell the subscriber this was the last automatic attempt."""
    row = (
        await session.execute(
            text(
                "SELECT sub.msisdn, sub.name, s.grace_ends_at FROM subscriptions s "
                "JOIN subscribers sub ON sub.id = s.subscriber_id WHERE s.id = :id"
            ),
            {"id": str(subscription_id)},
        )
    ).mappings().first()
    if row is None:
        return False
    await notifications.send_sms(
        session,
        tenant_id=tenant_id,
        recipient=str(row["msisdn"]),
        template_key="payment_failed_final",
        body=(
            f"Hi {row['name'] or 'there'}, we could not renew your internet. "
            "Please pay from the portal to avoid disconnection."
        ),
    )
    return True
