"""Starting a payment: quote, abuse guards and the provider call.

The heavy lifting lives in :mod:`nou.services.payments`; this module is the
per-resource entry point the API calls, and it adds the checks that belong before
a payment row is written: the package must be on sale, the number must be a
Kenyan MSISDN and a second tap within the idempotency window must return the
existing transaction instead of charging twice.

Specification: Chapter 11 §11.2–11.3.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.services import payments
from nou.utils.phone import PhoneError, normalise_phone

INITIATION_WINDOW_SECONDS = 60


async def quote(session: AsyncSession, package_version_id: uuid.UUID) -> dict[str, Any]:
    """The price and terms a checkout page shows before the tap."""
    row = (
        await session.execute(
            text(
                """
                SELECT v.id AS version_id, v.price_minor, v.billing_period_months,
                       v.speed_down_kbps, v.device_limit, v.grace_hours,
                       p.id AS package_id, p.code, p.name
                  FROM package_versions v
                  JOIN packages p ON p.id = v.package_id
                 WHERE v.id = :id AND p.is_active
                """
            ),
            {"id": str(package_version_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.PACKAGE_NOT_AVAILABLE)
    return dict(row)


async def existing_pending(
    session: AsyncSession, *, msisdn: str, package_version_id: uuid.UUID
) -> dict[str, Any] | None:
    """A pending transaction for the same number and package, if still fresh.

    A duplicate tap must not create a second debit prompt. The window is
    deliberately short so a genuinely abandoned attempt can be retried.
    """
    try:
        phone = normalise_phone(msisdn)
    except PhoneError as exc:
        raise NouError(ErrorCode.INVALID_PHONE) from exc
    row = (
        await session.execute(
            text(
                """
                SELECT p.id, p.provider_txn_id, p.status, p.amount_minor,
                       p.account_reference
                  FROM payment_transactions p
                  JOIN subscribers s ON s.id = p.subscriber_id
                 WHERE s.msisdn = :msisdn
                   AND p.package_version_id = :version
                   AND p.status = 'pending'
                   AND p.initiated_at > now() - make_interval(secs => :window)
                 ORDER BY p.initiated_at DESC
                 LIMIT 1
                """
            ),
            {
                "msisdn": phone,
                "version": str(package_version_id),
                "window": INITIATION_WINDOW_SECONDS,
            },
        )
    ).mappings().first()
    return dict(row) if row else None


async def initiate(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    msisdn: str,
    package_version_id: uuid.UUID,
    channel_id: uuid.UUID | None,
    callback_url: str,
) -> dict[str, Any]:
    """Normalise the number, check the package, then hand off to the provider."""
    try:
        phone = normalise_phone(msisdn)
    except PhoneError as exc:
        raise NouError(ErrorCode.INVALID_PHONE) from exc

    await quote(session, package_version_id)
    return await payments.initiate_payment(
        session,
        tenant_id=tenant_id,
        msisdn=phone,
        package_version_id=package_version_id,
        channel_id=channel_id,
        callback_url=callback_url,
    )


async def pending_for_subscriber(
    session: AsyncSession, subscriber_id: uuid.UUID
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                """
                SELECT id, amount_minor, status, provider_txn_id, initiated_at,
                       package_version_id
                  FROM payment_transactions
                 WHERE subscriber_id = :id AND status = 'pending'
                 ORDER BY initiated_at DESC
                """
            ),
            {"id": str(subscriber_id)},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def cancel_stale(session: AsyncSession, *, older_than_minutes: int = 30) -> int:
    """Expire prompts the provider never answered, so they stop blocking retries."""
    result = await session.execute(
        text(
            """
            UPDATE payment_transactions
               SET status = 'cancelled', failure_reason = 'initiation_expired',
                   updated_at = now()
             WHERE status = 'pending'
               AND initiated_at < now() - make_interval(mins => :minutes)
            """
        ),
        {"minutes": older_than_minutes},
    )
    return int(result.rowcount or 0)
