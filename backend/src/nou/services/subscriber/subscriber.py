"""Subscribers: identity, lookup and profile edits.

Inside a tenant the MSISDN is the key. Creating a subscriber is idempotent by
number so a portal payment and an ISP CSV import cannot produce two records for
the same person.

Specification: Chapter 8 §8.2-8.4.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.database import coerce_binds
from nou.core.errors import ErrorCode, NouError
from nou.utils.phone import PhoneError, normalise_phone

_SUMMARY_SQL = """
    SELECT sub.id, sub.msisdn, sub.name, sub.status, sub.email, sub.zone_id,
           sub.marketing_opt_in, sub.notes, sub.created_at, sub.updated_at,
           s.id AS subscription_id, s.state, s.current_period_start,
           s.current_period_end, s.grace_ends_at, p.name AS package_name,
           v.price_minor,
           COALESCE(pay.total_minor, 0) AS lifetime_minor
      FROM subscribers sub
      LEFT JOIN LATERAL (
        SELECT * FROM subscriptions x WHERE x.subscriber_id = sub.id
        ORDER BY x.created_at DESC LIMIT 1
      ) s ON true
      LEFT JOIN package_versions v ON v.id = s.package_version_id
      LEFT JOIN packages p ON p.id = v.package_id
      LEFT JOIN LATERAL (
        SELECT SUM(amount_minor) AS total_minor FROM payment_transactions y
        WHERE y.subscriber_id = sub.id AND y.status = 'succeeded'
      ) pay ON true
"""


def normalise(msisdn: str) -> str:
    try:
        return normalise_phone(msisdn)
    except PhoneError as exc:
        raise NouError(ErrorCode.INVALID_PHONE) from exc


async def get(session: AsyncSession, subscriber_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text(_SUMMARY_SQL + " WHERE sub.id = :id"), {"id": str(subscriber_id)}
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Subscriber not found.")
    return dict(row)


async def by_msisdn(session: AsyncSession, msisdn: str) -> dict[str, Any] | None:
    row = (
        await session.execute(
            text(_SUMMARY_SQL + " WHERE sub.msisdn = :msisdn"), {"msisdn": normalise(msisdn)}
        )
    ).mappings().first()
    return dict(row) if row else None


async def list_subscribers(
    session: AsyncSession,
    *,
    search: str | None = None,
    state: str | None = None,
    limit: int = 25,
) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                _SUMMARY_SQL
                + """
                WHERE (:search IS NULL OR sub.msisdn ILIKE '%' || :search || '%'
                       OR sub.name ILIKE '%' || :search || '%')
                  AND (:state IS NULL OR s.state = :state)
                ORDER BY sub.created_at DESC
                LIMIT :limit
                """
            ),
            coerce_binds({"search": search, "state": state, "limit": limit}),
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def create(
    session: AsyncSession,
    *,
    msisdn: str,
    name: str | None = None,
    email: str | None = None,
    zone_id: uuid.UUID | None = None,
    marketing_opt_in: bool = False,
    notes: str | None = None,
    status: str = "pending",
) -> dict[str, Any]:
    phone = normalise(msisdn)
    if await by_msisdn(session, phone) is not None:
        raise NouError(ErrorCode.ALREADY_EXISTS, detail="That number is already registered.")

    subscriber_id = uuid.uuid4()
    await session.execute(
        text(
            "INSERT INTO subscribers "
            "(id, msisdn, name, email, status, zone_id, notes, marketing_opt_in, "
            "created_at, updated_at) "
            "VALUES (:id, :msisdn, :name, :email, :status, :zone, :notes, :opt_in, now(), now())"
        ),
        {
            "id": str(subscriber_id),
            "msisdn": phone,
            "name": name,
            "email": email,
            "status": status,
            "zone": str(zone_id) if zone_id else None,
            "notes": notes,
            "opt_in": marketing_opt_in,
        },
    )
    return {"id": str(subscriber_id), "msisdn": phone, "status": status}


async def ensure(session: AsyncSession, msisdn: str) -> dict[str, Any]:
    """Return the subscriber for a number, creating a pending record if needed."""
    existing = await by_msisdn(session, msisdn)
    if existing is not None:
        return existing
    created = await create(session, msisdn=msisdn)
    return await get(session, uuid.UUID(str(created["id"])))


async def update(
    session: AsyncSession, subscriber_id: uuid.UUID, changes: dict[str, Any]
) -> dict[str, Any]:
    allowed = {"name", "email", "status", "zone_id", "notes", "marketing_opt_in"}
    values = {key: value for key, value in changes.items() if key in allowed and value is not None}
    if not values:
        return {"updated": False}
    if "zone_id" in values:
        values["zone_id"] = str(values["zone_id"])
    assignments = ", ".join(f"{key} = :{key}" for key in values)
    result = await session.execute(
        # ``assignments`` is filtered through the ``allowed`` allowlist above.
        text(f"UPDATE subscribers SET {assignments}, updated_at = now() WHERE id = :id"),  # noqa: S608
        {**values, "id": str(subscriber_id)},
    )
    if not result.rowcount:
        raise NouError(ErrorCode.NOT_FOUND, detail="Subscriber not found.")
    return {"updated": True, **values}


async def set_status(session: AsyncSession, subscriber_id: uuid.UUID, status: str) -> None:
    await session.execute(
        text("UPDATE subscribers SET status = :status, updated_at = now() WHERE id = :id"),
        {"id": str(subscriber_id), "status": status},
    )


async def touch(session: AsyncSession, subscriber_id: uuid.UUID) -> None:
    await session.execute(
        text("UPDATE subscribers SET last_seen_at = now(), updated_at = now() WHERE id = :id"),
        {"id": str(subscriber_id)},
    )
