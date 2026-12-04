"""Subscribers about to lose service, and the revenue that walks with them.

"At risk" means ending within the window, already in grace, or suspended with
time left in the suspension window. The ISP dashboard and the retention campaign
both read this.

Specification: Chapter 14 §14.4.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.services import lifecycle


async def list_at_risk(session: AsyncSession, *, days: int = 7) -> list[dict[str, Any]]:
    return await lifecycle.at_risk(session, days=days)


async def summary(session: AsyncSession, *, days: int = 7) -> dict[str, Any]:
    rows = await lifecycle.at_risk(session, days=days)
    by_state: dict[str, int] = {}
    revenue = 0
    for row in rows:
        state = str(row["state"])
        by_state[state] = by_state.get(state, 0) + 1
        revenue += int(row["price_minor"] or 0)
    return {
        "window_days": days,
        "count": len(rows),
        "by_state": by_state,
        "revenue_at_risk_minor": revenue,
    }


async def expiring_within(session: AsyncSession, *, days: int = 3) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                """
                SELECT s.id AS subscription_id, sub.msisdn, sub.name,
                       s.current_period_end, p.name AS package_name
                  FROM subscriptions s
                  JOIN subscribers sub ON sub.id = s.subscriber_id
                  JOIN package_versions v ON v.id = s.package_version_id
                  JOIN packages p ON p.id = v.package_id
                 WHERE s.state = 'active'
                   AND s.current_period_end BETWEEN now() AND now() + make_interval(days => :days)
                 ORDER BY s.current_period_end
                """
            ),
            {"days": days},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def churn_counts(session: AsyncSession, *, days: int = 30) -> dict[str, int]:
    row = (
        await session.execute(
            text(
                """
                SELECT
                  COUNT(*) FILTER (WHERE ended_reason = 'voluntary') AS voluntary,
                  COUNT(*) FILTER (WHERE ended_reason = 'suspension_window_elapsed') AS lapsed,
                  COUNT(*) FILTER (WHERE ended_reason = 'payment_abandoned') AS abandoned
                  FROM subscriptions
                 WHERE state = 'ended' AND ended_at > now() - make_interval(days => :days)
                """
            ),
            {"days": days},
        )
    ).mappings().one()
    return {key: int(row[key] or 0) for key in ("voluntary", "lapsed", "abandoned")}
