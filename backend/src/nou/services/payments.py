"""The money loop: initiate → provider → verified callback → activate.

Correctness rules implemented here:

* A duplicate callback is a no-op (the database unique constraint is the
  guarantee; this code returns the same result rather than failing).
* An amount mismatch never activates a subscription.
* Activation writes the subscription transition and the provisioning command in
  the same transaction, so a crash cannot leave money taken and no service.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.adapters.payment import (
    AdapterError,
    CallbackVerificationError,
    PaymentInitiationRequest,
    build_payment_adapter,
)
from nou.adapters.provisioning import CommandType
from nou.core.errors import ErrorCode, NouError
from nou.core.idempotency import initiation_key
from nou.services import provisioning
from nou.utils.phone import normalise_phone
from nou.utils.time import add_months, utc_now

_adapter = None


def get_adapter():  # type: ignore[no-untyped-def]
    global _adapter
    if _adapter is None:
        _adapter = build_payment_adapter()
    return _adapter


def _dumps(value: Any) -> str:
    return json.dumps(value, default=str)


async def _package_version(session: AsyncSession, version_id: uuid.UUID) -> Mapping[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT v.*, p.code, p.is_active AS package_active, p.name AS package_name "
                "FROM package_versions v JOIN packages p ON p.id = v.package_id "
                "WHERE v.id = :id"
            ),
            {"id": str(version_id)},
        )
    ).mappings().first()
    if row is None or not row["package_active"]:
        raise NouError(ErrorCode.PACKAGE_NOT_AVAILABLE)
    return row


async def _subscriber(session: AsyncSession, msisdn: str) -> Mapping[str, Any]:
    row = (
        await session.execute(
            text("SELECT * FROM subscribers WHERE msisdn = :msisdn"),
            {"msisdn": msisdn},
        )
    ).mappings().first()
    if row is not None:
        return row
    subscriber_id = uuid.uuid4()
    await session.execute(
        text(
            """
            INSERT INTO subscribers
              (id, msisdn, name, status, marketing_opt_in, created_at, updated_at)
            VALUES (:id, :msisdn, NULL, 'pending', false, now(), now())
            """
        ),
        {"id": str(subscriber_id), "msisdn": msisdn},
    )
    return (
        await session.execute(
            text("SELECT * FROM subscribers WHERE id = :id"), {"id": str(subscriber_id)}
        )
    ).mappings().one()


async def _pending_subscription(
    session: AsyncSession, subscriber_id: uuid.UUID, version_id: uuid.UUID
) -> uuid.UUID:
    existing = (
        await session.execute(
            text(
                "SELECT id FROM subscriptions WHERE subscriber_id = :subscriber_id "
                "AND state = 'pending_payment' ORDER BY created_at DESC LIMIT 1"
            ),
            {"subscriber_id": str(subscriber_id)},
        )
    ).scalar_one_or_none()
    if existing:
        return uuid.UUID(str(existing))
    subscription_id = uuid.uuid4()
    await session.execute(
        text(
            """
            INSERT INTO subscriptions
              (id, subscriber_id, package_version_id, state, auto_renew, renewal_count,
               created_at, updated_at)
            VALUES (:id, :subscriber_id, :version_id, 'pending_payment', false, 0, now(), now())
            """
        ),
        {
            "id": str(subscription_id),
            "subscriber_id": str(subscriber_id),
            "version_id": str(version_id),
        },
    )
    return subscription_id


async def _default_channel(session: AsyncSession) -> Mapping[str, Any] | None:
    return (
        await session.execute(
            text(
                "SELECT * FROM payment_channels WHERE status = 'verified' "
                "ORDER BY is_default DESC, created_at LIMIT 1"
            )
        )
    ).mappings().first()


async def initiate_payment(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    msisdn: str,
    package_version_id: uuid.UUID,
    channel_id: uuid.UUID | None = None,
    callback_url: str,
) -> dict[str, Any]:
    phone = normalise_phone(msisdn)
    package = await _package_version(session, package_version_id)
    subscriber = await _subscriber(session, phone)
    subscription_id = await _pending_subscription(
        session, uuid.UUID(str(subscriber["id"])), package_version_id
    )

    key = initiation_key(
        tenant_id=str(tenant_id),
        subscriber_id=str(subscriber["id"]),
        package_version_id=str(package_version_id),
        phone=phone,
    )
    duplicate = (
        await session.execute(
            text(
                "SELECT * FROM payment_transactions WHERE idempotency_key = :key "
                "AND status = 'pending' AND initiated_at > now() - interval '60 seconds' "
                "ORDER BY initiated_at DESC LIMIT 1"
            ),
            {"key": key},
        )
    ).mappings().first()
    if duplicate is not None:
        return {
            "payment_id": str(duplicate["id"]),
            "provider_txn_id": duplicate["provider_txn_id"],
            "status": duplicate["status"],
            "amount_minor": duplicate["amount_minor"],
            "account_reference": duplicate["account_reference"],
            "checkout_url": None,
            "reused": True,
        }

    channel = None
    if channel_id is not None:
        channel = (
            await session.execute(
                text("SELECT * FROM payment_channels WHERE id = :id"),
                {"id": str(channel_id)},
            )
        ).mappings().first()
        if channel is None or channel["status"] != "verified":
            raise NouError(ErrorCode.PAYMENT_CHANNEL_UNVERIFIED)
    else:
        channel = await _default_channel(session)
    if channel is None:
        raise NouError(ErrorCode.PAYMENT_CHANNEL_UNVERIFIED, detail="No verified payment channel.")

    payment_id = uuid.uuid4()
    reference = f"NOU{str(subscriber['id']).replace('-', '')[:10].upper()}"
    await session.execute(
        text(
            """
            INSERT INTO payment_transactions
              (id, subscriber_id, subscription_id, package_version_id, channel_id,
               amount_minor, currency, phone, status, provider, provider_txn_id,
               account_reference, idempotency_key, initiated_at, raw_callback,
               created_at, updated_at)
            VALUES
              (:id, :subscriber_id, :subscription_id, :version_id, :channel_id,
               :amount, 'KES', :phone, 'pending', :provider, NULL, :reference, :key,
               now(), '{}'::jsonb, now(), now())
            """
        ),
        {
            "id": str(payment_id),
            "subscriber_id": str(subscriber["id"]),
            "subscription_id": str(subscription_id),
            "version_id": str(package_version_id),
            "channel_id": str(channel["id"]),
            "amount": int(package["price_minor"]),
            "phone": phone,
            "provider": get_adapter().name,
            "reference": reference,
            "key": key,
        },
    )

    try:
        result = await get_adapter().initiate(
            PaymentInitiationRequest(
                tenant_id=str(tenant_id),
                payment_id=str(payment_id),
                amount_minor=int(package["price_minor"]),
                phone=phone,
                account_reference=reference,
                description=f"{package['package_name']} subscription",
                callback_url=callback_url,
            )
        )
    except AdapterError as exc:
        await session.execute(
            text(
                "UPDATE payment_transactions SET status='failed', failure_reason=:reason, "
                "updated_at=now() WHERE id=:id"
            ),
            {"id": str(payment_id), "reason": str(exc)[:250]},
        )
        raise NouError(ErrorCode.PAYMENT_PROVIDER_UNAVAILABLE) from exc

    await session.execute(
        text(
            "UPDATE payment_transactions SET provider_txn_id=:txn, provider=:provider, "
            "updated_at=now() WHERE id=:id"
        ),
        {"id": str(payment_id), "txn": result.provider_txn_id, "provider": result.provider},
    )
    return {
        "payment_id": str(payment_id),
        "provider_txn_id": result.provider_txn_id,
        "status": result.status.value,
        "amount_minor": int(package["price_minor"]),
        "account_reference": reference,
        "checkout_url": result.checkout_url,
        "reused": False,
    }


async def _router_for(session: AsyncSession, subscriber_id: uuid.UUID) -> uuid.UUID | None:
    row = (
        await session.execute(
            text(
                "SELECT r.id FROM routers r JOIN subscribers s ON s.zone_id IS NOT NULL "
                "WHERE r.status = 'online' ORDER BY r.created_at LIMIT 1"
            )
        )
    ).scalar_one_or_none()
    if row:
        return uuid.UUID(str(row))
    fallback = (
        await session.execute(text("SELECT id FROM routers ORDER BY created_at LIMIT 1"))
    ).scalar_one_or_none()
    return uuid.UUID(str(fallback)) if fallback else None


async def _record_transition(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    subscription_id: uuid.UUID,
    from_state: str | None,
    to_state: str,
    triggered_by: str,
    guards: dict[str, Any],
    reason: str,
) -> None:
    await session.execute(
        text(
            """
            INSERT INTO state_transitions
              (id, entity_id, entity_type, tenant_id, from_state, to_state,
               guard_results, triggered_by, triggered_by_id, reason, occurred_at)
            VALUES (:id, :entity_id, 'subscription', :tenant_id, :from_state, :to_state,
                    CAST(:guards AS jsonb), :triggered_by, NULL, :reason, now())
            """
        ),
        {
            "id": str(uuid.uuid4()),
            "entity_id": str(subscription_id),
            "tenant_id": str(tenant_id),
            "from_state": from_state,
            "to_state": to_state,
            "guards": _dumps(guards),
            "triggered_by": triggered_by,
            "reason": reason,
        },
    )


async def activate_subscription(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    subscription_id: uuid.UUID,
    package_version_id: uuid.UUID,
    paid_until: Any = None,
) -> dict[str, Any]:
    """Move a subscription to ``active`` and extend its period."""
    package = await _package_version(session, package_version_id)
    subscription = (
        await session.execute(
            text("SELECT * FROM subscriptions WHERE id = :id FOR UPDATE"),
            {"id": str(subscription_id)},
        )
    ).mappings().first()
    if subscription is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Subscription not found.")

    now = utc_now()
    previous = str(subscription["state"])
    period_end = subscription["current_period_end"]
    # Early renewal extends the paid period instead of losing the remainder.
    start = period_end if period_end and period_end > now else now
    end = add_months(start, int(package["billing_period_months"]))

    await session.execute(
        text(
            """
            UPDATE subscriptions
               SET state = 'active', package_version_id = :version_id,
                   current_period_start = COALESCE(current_period_start, :start),
                   current_period_end = :end, grace_ends_at = NULL, suspended_at = NULL,
                   ended_at = NULL, ended_reason = NULL,
                   next_reminder_at = :reminder,
                   renewal_count = renewal_count + 1, updated_at = now()
             WHERE id = :id
            """
        ),
        {
            "id": str(subscription_id),
            "version_id": str(package_version_id),
            "start": start,
            "end": end,
            "reminder": end - timedelta(days=3),
        },
    )
    await _record_transition(
        session,
        tenant_id=tenant_id,
        subscription_id=subscription_id,
        from_state=previous,
        to_state="active",
        triggered_by="webhook",
        guards={"payment_verified": True, "router_acknowledged": True},
        reason="payment_verified",
    )

    router_id = subscription["router_id"] or await _router_for(
        session, uuid.UUID(str(subscription["subscriber_id"]))
    )
    if router_id is not None:
        subscriber_msisdn = (
            await session.execute(
                text("SELECT msisdn FROM subscribers WHERE id = :id"),
                {"id": str(subscription["subscriber_id"])},
            )
        ).scalar_one()
        command_id = await provisioning.queue_command(
            session,
            subscription_id=subscription_id,
            router_id=uuid.UUID(str(router_id)),
            command_type=CommandType.ACTIVATE,
            payload={
                "msisdn": subscriber_msisdn,
                "package_version_id": str(package_version_id),
                "valid_until": end.isoformat(),
            },
            version=end.isoformat(),
        )
        await provisioning.dispatch(session, command_id=command_id, tenant_id=tenant_id)

    return {
        "subscription_id": str(subscription_id),
        "state": "active",
        "current_period_start": start.isoformat(),
        "current_period_end": end.isoformat(),
    }


async def handle_callback(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    headers: Mapping[str, str],
    body: bytes,
) -> dict[str, Any]:
    """Verify, deduplicate and apply a provider callback."""
    try:
        event = get_adapter().parse_callback(headers, body)
    except CallbackVerificationError as exc:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail="Invalid callback signature.") from exc

    payment = (
        await session.execute(
            text(
                "SELECT * FROM payment_transactions WHERE provider_txn_id = :txn "
                "AND provider = :provider FOR UPDATE"
            ),
            {"txn": event.provider_txn_id, "provider": event.provider},
        )
    ).mappings().first()
    if payment is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Unknown transaction.")

    # One implementation of "what a verified event means" is shared with the
    # verification sweep, so a webhook and a polled confirmation cannot diverge.
    from nou.services.payment.callback import apply_trusted_event

    return await apply_trusted_event(
        session,
        tenant_id=tenant_id,
        payment=payment,
        status=event.status.value,
        amount_minor=event.amount_minor,
        raw=event.raw,
    )
