"""Vouchers: printed codes sold by agents.

A voucher is a bearer instrument: the code identifies the batch, the PIN proves
possession. Only the PIN hash is stored. Redemption is a single transaction that
flips the voucher, creates the subscription and activates it, so two agents
redeeming the same code cannot both win.

Specification: Chapter 10 §10.6.
"""

from __future__ import annotations

import hashlib
import secrets
import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.database import coerce_binds
from nou.core.errors import ErrorCode, NouError
from nou.services import payments
from nou.utils.phone import PhoneError, normalise_phone

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def hash_pin(pin: str) -> str:
    return hashlib.sha256(pin.encode("utf-8")).hexdigest()


def _code(prefix: str) -> str:
    body = "".join(secrets.choice(CODE_ALPHABET) for _ in range(8))
    return f"{prefix}-{body[:4]}-{body[4:]}"


def _pin() -> str:
    return f"{secrets.randbelow(9000) + 1000}"


async def create_batch(
    session: AsyncSession,
    *,
    package_version_id: uuid.UUID,
    quantity: int,
    name: str,
    value_minor: int,
    prefix: str = "NOU",
    expires_in_days: int | None = None,
    created_by: uuid.UUID | None = None,
) -> dict[str, Any]:
    batch_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO voucher_batches "
            "(id, name, quantity, value_minor, package_version_id, created_by, expires_at, "
            "created_at, updated_at) "
            "VALUES (:id, :name, :quantity, :value, :version, :by, "
            "CASE WHEN :days IS NULL THEN NULL ELSE now() + make_interval(days => :days) END, "
            "now(), now())"
        ),
        {
            "id": str(batch_id),
            "name": name,
            "quantity": quantity,
            "value": value_minor,
            "version": str(package_version_id),
            "by": str(created_by) if created_by else None,
            "days": expires_in_days,
        },
    )

    rows = []
    codes: list[str] = []
    for _ in range(quantity):
        code = _code(prefix)
        pin = _pin()
        codes.append(f"{code}:{pin}")
        rows.append(
            {
                "id": str(uuid.uuid4()),
                "batch": str(batch_id),
                "code": code,
                "pin_hash": hash_pin(pin),
            }
        )
    await session.execute(
        text(
            "INSERT INTO vouchers (id, batch_id, code, pin_hash, status, created_at, updated_at) "
            "VALUES (:id, :batch, :code, :pin_hash, 'issued', now(), now())"
        ),
        rows,
    )
    return {"batch_id": str(batch_id), "quantity": quantity, "codes": codes}


async def redeem(
    session: AsyncSession, *, tenant_id: uuid.UUID, msisdn: str, code: str, pin: str
) -> dict[str, Any]:
    try:
        phone = normalise_phone(msisdn)
    except PhoneError as exc:
        raise NouError(ErrorCode.INVALID_PHONE) from exc

    voucher = (
        await session.execute(
            text(
                "SELECT v.*, b.package_version_id FROM vouchers v "
                "JOIN voucher_batches b ON b.id = v.batch_id "
                "WHERE upper(v.code) = upper(:code) FOR UPDATE"
            ),
            {"code": code.strip()},
        )
    ).mappings().first()
    if voucher is None:
        raise NouError(ErrorCode.VOUCHER_INVALID)
    if voucher["status"] != "issued":
        raise NouError(ErrorCode.VOUCHER_ALREADY_USED)
    if voucher["pin_hash"] != hash_pin(pin.strip()):
        raise NouError(ErrorCode.VOUCHER_INVALID, detail="Voucher PIN is incorrect.")

    subscriber_id = (
        await session.execute(
            text("SELECT id FROM subscribers WHERE msisdn = :msisdn"), {"msisdn": phone}
        )
    ).scalar_one_or_none()
    if subscriber_id is None:
        subscriber_id = uuid.uuid4()
        await session.execute(
            text(
                "INSERT INTO subscribers (id, msisdn, status, created_at, updated_at) "
                "VALUES (:id, :msisdn, 'active', now(), now())"
            ),
            {"id": str(subscriber_id), "msisdn": phone},
        )

    subscription_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO subscriptions (id, subscriber_id, package_version_id, state, "
            "auto_renew, renewal_count, created_at, updated_at) "
            "VALUES (:id, :subscriber, :version, 'pending_payment', false, 0, now(), now())"
        ),
        {
            "id": str(subscription_id),
            "subscriber": str(subscriber_id),
            "version": str(voucher["package_version_id"]),
        },
    )
    await session.execute(
        text(
            "UPDATE vouchers SET status = 'redeemed', redeemed_by = :subscriber, "
            "redeemed_at = now(), updated_at = now() WHERE id = :id"
        ),
        {"id": str(voucher["id"]), "subscriber": str(subscriber_id)},
    )
    activation = await payments.activate_subscription(
        session,
        tenant_id=tenant_id,
        subscription_id=subscription_id,
        package_version_id=uuid.UUID(str(voucher["package_version_id"])),
    )
    return {"redeemed": True, "subscription": activation}


async def list_vouchers(
    session: AsyncSession, *, batch_id: uuid.UUID | None = None, limit: int = 100
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, batch_id, code, status, redeemed_by, redeemed_at, expires_at, created_at "
                "FROM vouchers WHERE (:batch IS NULL OR batch_id = :batch) "
                "ORDER BY created_at DESC LIMIT :limit"
            ),
            coerce_binds({"batch": batch_id, "limit": limit}),
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def batches(session: AsyncSession, *, limit: int = 50) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT b.id, b.name, b.quantity, b.value_minor, b.package_version_id, "
                "b.expires_at, b.created_at, "
                "COUNT(v.id) FILTER (WHERE v.status = 'redeemed') AS redeemed "
                "FROM voucher_batches b LEFT JOIN vouchers v ON v.batch_id = b.id "
                "GROUP BY b.id ORDER BY b.created_at DESC LIMIT :limit"
            ),
            {"limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]
