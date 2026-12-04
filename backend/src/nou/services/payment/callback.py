"""Applying a trusted provider event to a payment.

Two doors lead here: the signed webhook and the verification sweep. Both must
produce exactly the same result, so both call :func:`apply_trusted_event` after
they have established that the event is genuine.

Rules:
* a duplicate success returns the same answer and charges nothing;
* an amount mismatch fails the payment and activates nothing;
* success writes the activation and the router command in the same transaction.

Specification: Chapter 11 §11.4–11.6.
"""

from __future__ import annotations

import json
import uuid
from typing import Any, Mapping

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.services import notifications, payments

SUCCESS = "succeeded"
FAILED = "failed"


def _dumps(value: Any) -> str:
    return json.dumps(value, default=str)


async def apply_trusted_event(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    payment: Mapping[str, Any],
    status: str,
    amount_minor: int | None,
    raw: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Apply one verified provider event. Idempotent by payment status."""
    payment_id = uuid.UUID(str(payment["id"]))
    if payment["status"] == SUCCESS and status == SUCCESS:
        return {
            "payment_id": str(payment_id),
            "status": SUCCESS,
            "duplicate": True,
            "subscription_id": (
                str(payment["subscription_id"]) if payment["subscription_id"] else None
            ),
        }

    if amount_minor is not None and int(amount_minor) != int(payment["amount_minor"]):
        await session.execute(
            text(
                "UPDATE payment_transactions SET status = 'failed', "
                "failure_reason = 'amount_mismatch', raw_callback = CAST(:raw AS jsonb), "
                "updated_at = now() WHERE id = :id"
            ),
            {"id": str(payment_id), "raw": _dumps(raw or {"amount_minor": amount_minor})},
        )
        raise NouError(
            ErrorCode.INVALID_AMOUNT,
            detail="Provider amount does not match the initiated amount.",
        )

    if status != SUCCESS:
        await session.execute(
            text(
                "UPDATE payment_transactions SET status = :status, failure_reason = :reason, "
                "raw_callback = CAST(:raw AS jsonb), updated_at = now() WHERE id = :id"
            ),
            {
                "id": str(payment_id),
                "status": status,
                "reason": f"provider_{status}",
                "raw": _dumps(raw or {}),
            },
        )
        return {
            "payment_id": str(payment_id),
            "status": status,
            "duplicate": False,
            "subscription_id": (
                str(payment["subscription_id"]) if payment["subscription_id"] else None
            ),
        }

    await session.execute(
        text(
            "UPDATE payment_transactions SET status = 'succeeded', verified_at = now(), "
            "raw_callback = CAST(:raw AS jsonb), updated_at = now() WHERE id = :id"
        ),
        {"id": str(payment_id), "raw": _dumps(raw or {})},
    )
    await session.execute(
        text("UPDATE subscribers SET status = 'active', updated_at = now() WHERE id = :id"),
        {"id": str(payment["subscriber_id"])},
    )

    activation = None
    if payment["subscription_id"]:
        activation = await payments.activate_subscription(
            session,
            tenant_id=tenant_id,
            subscription_id=uuid.UUID(str(payment["subscription_id"])),
            package_version_id=uuid.UUID(str(payment["package_version_id"])),
        )

    subscriber = (
        await session.execute(
            text("SELECT msisdn, name FROM subscribers WHERE id = :id"),
            {"id": str(payment["subscriber_id"])},
        )
    ).mappings().one()
    await notifications.send_sms(
        session,
        tenant_id=tenant_id,
        recipient=str(subscriber["msisdn"]),
        subscriber_id=uuid.UUID(str(payment["subscriber_id"])),
        template_key="payment_success",
        body=(
            f"Hi {subscriber['name'] or 'there'}, payment of KES "
            f"{int(payment['amount_minor']) / 100:,.0f} received. Your internet is "
            f"active until {(activation or {}).get('current_period_end', '')[:10]}. SafariNet."
        ),
    )

    return {
        "payment_id": str(payment_id),
        "status": SUCCESS,
        "duplicate": False,
        "subscription": activation,
    }


async def apply(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    headers: Mapping[str, str],
    body: bytes,
) -> dict[str, Any]:
    """Verify the signature, then apply the event."""
    return await payments.handle_callback(
        session, tenant_id=tenant_id, headers=headers, body=body
    )


async def load_for_provider(
    session: AsyncSession, *, provider: str, provider_txn_id: str, lock: bool = True
) -> Mapping[str, Any] | None:
    suffix = " FOR UPDATE" if lock else ""
    return (
        await session.execute(
            text(
                # `suffix` is a constant chosen here, never user input.
                "SELECT * FROM payment_transactions "  # noqa: S608
                "WHERE provider = :provider AND provider_txn_id = :txn" + suffix
            ),
            {"provider": provider, "txn": provider_txn_id},
        )
    ).mappings().first()


async def confirmed_for_subscription(
    session: AsyncSession, subscription_id: uuid.UUID
) -> dict[str, Any] | None:
    row = (
        await session.execute(
            text(
                "SELECT id, amount_minor, verified_at, provider_txn_id "
                "FROM payment_transactions "
                "WHERE subscription_id = :id AND status = 'succeeded' "
                "ORDER BY verified_at DESC LIMIT 1"
            ),
            {"id": str(subscription_id)},
        )
    ).mappings().first()
    return dict(row) if row else None
