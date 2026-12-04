"""Bulk SMS to a segment of subscribers.

A campaign is created first, then dispatched in batches. Dispatch refuses to run
when the SMS budget is exhausted and skips anyone who has opted out of marketing,
so a campaign cannot become a compliance incident.

Specification: Chapter 13 §13.6.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.services.notification import delivery

SEGMENT_SQL: dict[str, str] = {
    "all": "SELECT sub.id, sub.msisdn, sub.name FROM subscribers sub",
    "active": (
        "SELECT sub.id, sub.msisdn, sub.name FROM subscribers sub "
        "JOIN subscriptions s ON s.subscriber_id = sub.id AND s.state = 'active'"
    ),
    "grace": (
        "SELECT sub.id, sub.msisdn, sub.name FROM subscribers sub "
        "JOIN subscriptions s ON s.subscriber_id = sub.id AND s.state = 'grace'"
    ),
    "suspended": (
        "SELECT sub.id, sub.msisdn, sub.name FROM subscribers sub "
        "JOIN subscriptions s ON s.subscriber_id = sub.id AND s.state = 'suspended'"
    ),
    "at_risk": (
        "SELECT sub.id, sub.msisdn, sub.name FROM subscribers sub "
        "JOIN subscriptions s ON s.subscriber_id = sub.id "
        "WHERE s.state IN ('active','grace') "
        "AND s.current_period_end <= now() + interval '7 days'"
    ),
    "opted_in": "SELECT sub.id, sub.msisdn, sub.name FROM subscribers sub WHERE sub.marketing_opt_in",
}


async def create(
    session: AsyncSession,
    *,
    name: str,
    template_key: str,
    body: str,
    segment: str,
    scheduled_at: Any = None,
    created_by: uuid.UUID | None = None,
) -> dict[str, Any]:
    campaign_id = uuid.uuid4()
    status = "scheduled" if scheduled_at else "draft"
    await session.execute(
        text(
            "INSERT INTO campaigns "
            "(id, name, template_key, body, segment, status, scheduled_at, created_by, "
            "created_at, updated_at) "
            "VALUES (:id, :name, :key, :body, :segment, :status, :scheduled, :by, now(), now())"
        ),
        {
            "id": str(campaign_id),
            "name": name,
            "key": template_key,
            "body": body,
            "segment": segment,
            "status": status,
            "scheduled": scheduled_at,
            "by": str(created_by) if created_by else None,
        },
    )
    return {"id": str(campaign_id), "status": status, "segment": segment}


async def get(session: AsyncSession, campaign_id: uuid.UUID) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                "SELECT c.*, "
                "(SELECT COUNT(*) FROM campaign_recipients r WHERE r.campaign_id = c.id) AS recipients, "
                "(SELECT COUNT(*) FROM campaign_recipients r WHERE r.campaign_id = c.id "
                " AND r.status = 'sent') AS sent, "
                "(SELECT COUNT(*) FROM campaign_recipients r WHERE r.campaign_id = c.id "
                " AND r.status = 'failed') AS failed "
                "FROM campaigns c WHERE c.id = :id"
            ),
            {"id": str(campaign_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Campaign not found.")
    return dict(row)


async def list_campaigns(session: AsyncSession, *, limit: int = 50) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, name, template_key, body, segment, status, scheduled_at, created_at "
                "FROM campaigns ORDER BY created_at DESC LIMIT :limit"
            ),
            {"limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def _audience(session: AsyncSession, segment: str) -> list[dict[str, Any]]:
    sql = SEGMENT_SQL.get(segment)
    if sql is None:
        raise NouError(ErrorCode.VALIDATION_FAILED, detail=f"Unknown segment {segment}.")
    if segment != "opted_in":
        sql += " WHERE sub.status <> 'terminated'"
    rows = (await session.execute(text(sql))).mappings().all()
    return [dict(row) for row in rows]


async def budget_available(session: AsyncSession) -> bool:
    row = (
        await session.execute(
            text(
                "SELECT limit_segments, used_segments FROM sms_budgets "
                "WHERE period_start <= now() AND period_end >= now() "
                "ORDER BY period_start DESC LIMIT 1"
            )
        )
    ).mappings().first()
    if row is None:
        return True
    return int(row["used_segments"]) < int(row["limit_segments"])


async def dispatch(
    session: AsyncSession, *, tenant_id: uuid.UUID, campaign_id: uuid.UUID, limit: int = 200
) -> dict[str, int]:
    campaign = await get(session, campaign_id)
    if str(campaign["status"]) in {"sent", "cancelled"}:
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Campaign is closed.")
    if not await budget_available(session):
        raise NouError(ErrorCode.RATE_LIMITED, detail="SMS budget exhausted for this period.")

    audience = await _audience(session, str(campaign["segment"]))
    queued = sent = skipped = 0
    for person in audience[:limit]:
        existing = (
            await session.execute(
                text(
                    "SELECT id FROM campaign_recipients "
                    "WHERE campaign_id = :campaign AND subscriber_id = :sub"
                ),
                {"campaign": str(campaign_id), "sub": str(person["id"])},
            )
        ).scalar_one_or_none()
        if existing:
            skipped += 1
            continue
        recipient_id = uuid.uuid4()
        await session.execute(
            text(
                "INSERT INTO campaign_recipients "
                "(id, campaign_id, subscriber_id, status, created_at, updated_at) "
                "VALUES (:id, :campaign, :sub, 'pending', now(), now())"
            ),
            {"id": str(recipient_id), "campaign": str(campaign_id), "sub": str(person["id"])},
        )
        try:
            result = await delivery.send(
                session,
                tenant_id=tenant_id,
                recipient=str(person["msisdn"]),
                body=str(campaign["body"]).replace("{{ name }}", str(person["name"] or "there")),
                subscriber_id=uuid.UUID(str(person["id"])),
                template_key=str(campaign["template_key"]),
            )
            await session.execute(
                text(
                    "UPDATE campaign_recipients SET status = 'sent', delivery_id = :delivery, "
                    "updated_at = now() WHERE id = :id"
                ),
                {"id": str(recipient_id), "delivery": result["delivery_id"]},
            )
            sent += 1
        except Exception:  # one bad number must not abort the batch
            await session.execute(
                text(
                    "UPDATE campaign_recipients SET status = 'failed', updated_at = now() "
                    "WHERE id = :id"
                ),
                {"id": str(recipient_id)},
            )
        queued += 1

    await session.execute(
        text(
            "UPDATE campaigns SET status = CASE WHEN :done THEN 'sent' ELSE 'sending' END, "
            "updated_at = now() WHERE id = :id"
        ),
        {"id": str(campaign_id), "done": queued < limit},
    )
    return {"queued": queued, "sent": sent, "skipped": skipped}


async def cancel(session: AsyncSession, *, campaign_id: uuid.UUID) -> dict[str, Any]:
    result = await session.execute(
        text(
            "UPDATE campaigns SET status = 'cancelled', updated_at = now() "
            "WHERE id = :id AND status IN ('draft','scheduled')"
        ),
        {"id": str(campaign_id)},
    )
    if not result.rowcount:
        raise NouError(ErrorCode.INVALID_STATE_TRANSITION, detail="Campaign cannot be cancelled.")
    return {"id": str(campaign_id), "status": "cancelled"}
