"""The sweep that turns scheduled campaigns into sent messages.

Kept separate from :mod:`nou.services.notification.campaign` so the batch size is
a worker concern: the beat job dispatches a little at a time and re-queues itself
until a campaign is finished.

Specification: Chapter 13 §13.6.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.services.notification import campaign as campaign_service

BATCH_SIZE = 100


async def due_campaigns(session: AsyncSession, *, limit: int = 5) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT id, name, status FROM campaigns "
                "WHERE status IN ('scheduled','sending') "
                "AND (scheduled_at IS NULL OR scheduled_at <= now()) "
                "ORDER BY scheduled_at NULLS FIRST LIMIT :limit"
            ),
            {"limit": limit},
        )
    ).mappings().all()
    return [dict(row) for row in rows]


async def run(
    session: AsyncSession, *, tenant_id: uuid.UUID, batch_size: int = BATCH_SIZE
) -> dict[str, int]:
    totals = {"campaigns": 0, "queued": 0, "sent": 0, "skipped": 0}
    for row in await due_campaigns(session):
        result = await campaign_service.dispatch(
            session,
            tenant_id=tenant_id,
            campaign_id=uuid.UUID(str(row["id"])),
            limit=batch_size,
        )
        totals["campaigns"] += 1
        totals["queued"] += result["queued"]
        totals["sent"] += result["sent"]
        totals["skipped"] += result["skipped"]
    return totals


async def dispatch_one(
    session: AsyncSession, *, tenant_id: uuid.UUID, campaign_id: uuid.UUID, batch_size: int = BATCH_SIZE
) -> dict[str, int]:
    return await campaign_service.dispatch(
        session, tenant_id=tenant_id, campaign_id=campaign_id, limit=batch_size
    )
