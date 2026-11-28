"""The payment use cases the API and the workers share.

Routes should not decide what a confirmed payment means, and neither should a
worker. Both call these three functions:

* :func:`purchase` — buy or renew a package by starting a payment;
* :func:`on_confirmed` — apply a verified event (webhook or sweep);
* :func:`renewal_quote` — what an automatic renewal would cost right now.

Specification: Chapter 11 §11.1–11.5.
"""

from __future__ import annotations

import uuid
from typing import Any, Mapping

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.services.payment import callback as callback_service
from nou.services.payment import initiation
from nou.services.payment import verification


async def purchase(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    msisdn: str,
    package_version_id: uuid.UUID,
    channel_id: uuid.UUID | None,
    callback_url: str,
) -> dict[str, Any]:
    return await initiation.initiate(
        session,
        tenant_id=tenant_id,
        msisdn=msisdn,
        package_version_id=package_version_id,
        channel_id=channel_id,
        callback_url=callback_url,
    )


async def on_confirmed(
    session: AsyncSession, *, tenant_id: uuid.UUID, payment: Mapping[str, Any], raw: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    return await callback_service.apply_trusted_event(
        session,
        tenant_id=tenant_id,
        payment=payment,
        status="succeeded",
        amount_minor=int(payment["amount_minor"]),
        raw=raw,
    )


async def confirm_by_id(
    session: AsyncSession, *, tenant_id: uuid.UUID, payment_id: uuid.UUID
) -> dict[str, Any]:
    payment = (
        await session.execute(
            text("SELECT * FROM payment_transactions WHERE id = :id FOR UPDATE"),
            {"id": str(payment_id)},
        )
    ).mappings().first()
    if payment is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Payment not found.")
    return await on_confirmed(session, tenant_id=tenant_id, payment=payment)


async def renewal_quote(
    session: AsyncSession, *, subscription_id: uuid.UUID
) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                """
                SELECT s.id AS subscription_id, s.package_version_id, s.state,
                       s.current_period_end, p.name AS package_name,
                       v.price_minor, v.billing_period_months
                  FROM subscriptions s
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


async def verify_pending(
    session: AsyncSession, *, tenant_id: uuid.UUID, limit: int = 25
) -> dict[str, int]:
    return await verification.verify_pending(session, tenant_id=tenant_id, limit=limit)
