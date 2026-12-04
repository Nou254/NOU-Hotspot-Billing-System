"""Whether a subscriber may buy, renew or connect right now.

These checks are advisory for the portal and mandatory for the API: a package
that is not on sale, a terminated subscriber or a full device slot must all be
refused before money moves.

Specification: Chapter 8 §8.6, Chapter 10 §10.5.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError


async def can_purchase(
    session: AsyncSession, *, subscriber_id: uuid.UUID | None, package_version_id: uuid.UUID
) -> dict[str, Any]:
    package = (
        await session.execute(
            text(
                "SELECT v.id, p.is_active, p.name FROM package_versions v "
                "JOIN packages p ON p.id = v.package_id WHERE v.id = :id"
            ),
            {"id": str(package_version_id)},
        )
    ).mappings().first()
    if package is None or not package["is_active"]:
        return {"allowed": False, "reason": "package_unavailable"}

    if subscriber_id is None:
        return {"allowed": True, "reason": None}

    subscriber = (
        await session.execute(
            text("SELECT status FROM subscribers WHERE id = :id"),
            {"id": str(subscriber_id)},
        )
    ).scalar_one_or_none()
    if subscriber is None:
        return {"allowed": False, "reason": "subscriber_unknown"}
    if subscriber == "terminated":
        return {"allowed": False, "reason": "subscriber_terminated"}
    return {"allowed": True, "reason": None}


async def assert_can_purchase(
    session: AsyncSession, *, subscriber_id: uuid.UUID | None, package_version_id: uuid.UUID
) -> None:
    verdict = await can_purchase(
        session, subscriber_id=subscriber_id, package_version_id=package_version_id
    )
    if verdict["allowed"]:
        return
    if verdict["reason"] == "package_unavailable":
        raise NouError(ErrorCode.PACKAGE_NOT_AVAILABLE)
    raise NouError(ErrorCode.FORBIDDEN, detail=f"Cannot purchase: {verdict['reason']}.")


async def device_slot_free(
    session: AsyncSession, *, subscriber_id: uuid.UUID, device_limit: int
) -> bool:
    used = (
        await session.execute(
            text(
                "SELECT COUNT(*) FROM subscriber_devices "
                "WHERE subscriber_id = :id AND is_blocked = false"
            ),
            {"id": str(subscriber_id)},
        )
    ).scalar_one()
    return int(used) < device_limit


async def connection_state(session: AsyncSession, msisdn: str) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                """
                SELECT sub.id AS subscriber_id, sub.status AS subscriber_status,
                       s.id AS subscription_id, s.state, s.current_period_end,
                       s.grace_ends_at, s.auto_renew
                  FROM subscribers sub
                  LEFT JOIN LATERAL (
                    SELECT * FROM subscriptions x WHERE x.subscriber_id = sub.id
                    ORDER BY x.created_at DESC LIMIT 1
                  ) s ON true
                 WHERE sub.msisdn = :msisdn
                """
            ),
            {"msisdn": msisdn},
        )
    ).mappings().first()
    if row is None:
        return {"msisdn": msisdn, "state": "unknown", "allowed": False}
    state = row["state"] or "none"
    return {
        **dict(row),
        "msisdn": msisdn,
        "allowed": state in {"active", "grace"},
    }
