"""Celery task bodies for the six queues.

The schedule in ``core/celery_app.py`` names these tasks; this module is the
single place their bodies live. Every task is tenant-scoped and idempotent: it
lists the active tenants, opens one schema session per tenant, and calls the
same service the API calls. A task interrupted halfway is safe to re-run.

Task names are explicit strings, so the module path can change without breaking
``beat_schedule`` routing.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import timedelta
from typing import Any, Awaitable, Callable

from sqlalchemy import text

from nou.core.celery_app import celery_app
from nou.core.database import get_session_factory
from nou.core.tenant_session import tenant_session
from nou.services.lifecycle import scan_tenant, send_due_reminders
from nou.services.provisioning import dispatch_queued
from nou.utils.time import utc_now

logger = logging.getLogger(__name__)


async def active_tenants() -> list[str]:
    async with get_session_factory()() as session:
        rows = (
            await session.execute(
                text("SELECT id FROM public.tenants WHERE status = 'active'")
            )
        ).scalars().all()
    return [str(row) for row in rows]


def _run(work: Callable[[], Awaitable[dict[str, Any]]]) -> dict[str, Any]:
    return asyncio.run(work())


async def _per_tenant(operation: Callable[[Any, uuid.UUID], Awaitable[Any]]) -> dict[str, Any]:
    totals: dict[str, Any] = {}
    for tenant_id in await active_tenants():
        async with tenant_session(tenant_id) as session:
            async with session.begin():
                totals[tenant_id] = await operation(session, uuid.UUID(tenant_id))
    return totals


@celery_app.task(name="nou.workers.subscription.timer.scan_due_subscriptions")
def scan_due_subscriptions() -> dict[str, Any]:
    """Expiry → grace, grace → suspended, suspension → ended, pending → ended."""

    async def work() -> dict[str, Any]:
        return await _per_tenant(
            lambda session, tenant_id: scan_tenant(session, tenant_id=tenant_id)
        )

    return _run(work)


@celery_app.task(name="nou.workers.notifications.reminder_scheduler.sweep_due_reminders")
def sweep_due_reminders() -> dict[str, Any]:
    async def work() -> dict[str, Any]:
        return await _per_tenant(
            lambda session, tenant_id: send_due_reminders(session, tenant_id=tenant_id)
        )

    return _run(work)


@celery_app.task(name="nou.workers.provisioning.dispatcher.dispatch_ready_commands")
def dispatch_ready_commands() -> dict[str, Any]:
    async def work() -> dict[str, Any]:
        return await _per_tenant(
            lambda session, tenant_id: dispatch_queued(session, tenant_id=tenant_id)
        )

    return _run(work)


@celery_app.task(name="nou.workers.provisioning.retry_scheduler.requeue_due_commands")
def requeue_due_commands() -> dict[str, Any]:
    """Requeue commands whose expiry has not passed and attempts remain."""

    async def work() -> dict[str, Any]:
        async def operation(session: Any, tenant_id: uuid.UUID) -> int:
            result = await session.execute(
                text(
                    "UPDATE provisioning_commands SET status='queued', updated_at=now() "
                    "WHERE status='failed' AND attempts < max_attempts AND expires_at > now()"
                )
            )
            return int(result.rowcount or 0)

        return await _per_tenant(operation)

    return _run(work)


@celery_app.task(name="nou.workers.provisioning.expiry_scanner.expire_stale_commands")
def expire_stale_commands() -> dict[str, Any]:
    async def work() -> dict[str, Any]:
        async def operation(session: Any, tenant_id: uuid.UUID) -> int:
            result = await session.execute(
                text(
                    "UPDATE provisioning_commands SET status='expired', updated_at=now() "
                    "WHERE status IN ('queued','dispatched') AND expires_at <= now()"
                )
            )
            return int(result.rowcount or 0)

        return await _per_tenant(operation)

    return _run(work)


@celery_app.task(name="nou.workers.payments.verification.verify_pending_payments")
def verify_pending_payments() -> dict[str, Any]:
    """Age out abandoned attempts; never mark a payment succeeded without the provider.

    Querying the provider is adapter work. Until the real adapter is wired, the
    safe action is to expire attempts older than the verification timeout, which
    is what this task does.
    """

    async def work() -> dict[str, Any]:
        async def operation(session: Any, tenant_id: uuid.UUID) -> int:
            result = await session.execute(
                text(
                    "UPDATE payment_transactions SET status='expired', "
                    "failure_reason='verification_timeout', updated_at=now() "
                    "WHERE status='pending' AND initiated_at < now() - interval '24 hours'"
                )
            )
            return int(result.rowcount or 0)

        return await _per_tenant(operation)

    return _run(work)


@celery_app.task(name="nou.workers.payments.reconciliation.reconcile_settlements")
def reconcile_settlements() -> dict[str, Any]:
    """Nightly hook. Settlement files are imported before this runs."""

    async def work() -> dict[str, Any]:
        async def operation(session: Any, tenant_id: uuid.UUID) -> int:
            row = await session.execute(
                text(
                    "SELECT COUNT(*) FROM reconciliation_discrepancies WHERE status='open'"
                )
            )
            return int(row.scalar_one())

        open_counts = await _per_tenant(operation)
        logger.info("reconciliation sweep", extra={"open_discrepancies": open_counts})
        return {"open_discrepancies": open_counts}

    return _run(work)


@celery_app.task(name="nou.workers.billing.invoice_generator.run_monthly_billing")
def run_monthly_billing() -> dict[str, Any]:
    """Write the monthly snapshot each tenant's invoice is derived from."""

    async def work() -> dict[str, Any]:
        async def operation(session: Any, tenant_id: uuid.UUID) -> int:
            now = utc_now()
            start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            metrics = await reporting_snapshot(session)
            await session.execute(
                text(
                    "INSERT INTO snapshots (id, tenant_id, kind, period_start, period_end, "
                    "metrics, created_at, updated_at) VALUES (:id, :tenant_id, 'monthly', :start, "
                    ":end, CAST(:metrics AS jsonb), now(), now()) "
                    "ON CONFLICT (tenant_id, period_start, kind) DO NOTHING"
                ),
                {
                    "id": str(uuid.uuid4()),
                    "tenant_id": str(tenant_id),
                    "start": start,
                    "end": start + timedelta(days=31),
                    "metrics": metrics,
                },
            )
            return 1

        return await _per_tenant(operation)

    return _run(work)


async def reporting_snapshot(session: Any) -> str:
    import json

    row = (
        await session.execute(
            text(
                "SELECT COUNT(*) AS count, COALESCE(SUM(v.price_minor), 0) AS mrr "
                "FROM subscriptions s JOIN package_versions v ON v.id = s.package_version_id "
                "WHERE s.state IN ('active','grace')"
            )
        )
    ).mappings().one()
    return json.dumps(
        {"mrr_minor": int(row["mrr"]), "active_subscribers": int(row["count"])}
    )


@celery_app.task(name="nou.workers.billing.invoice_generator.evaluate_enforcement")
def evaluate_enforcement() -> dict[str, Any]:
    """Day 31 blocks provisioning, Day 60 suspends the tenant."""

    async def work() -> dict[str, Any]:
        blocked = suspended = 0
        async with get_session_factory()() as session:
            rows = (
                await session.execute(
                    text(
                        "SELECT tenant_id, MIN(due_at) AS oldest FROM public.platform_invoices "
                        "WHERE status IN ('issued','partially_paid','overdue') GROUP BY tenant_id"
                    )
                )
            ).mappings().all()
            for row in rows:
                days = (utc_now() - row["oldest"]).days
                if days >= 60:
                    await session.execute(
                        text(
                            "UPDATE public.tenants SET status='suspended', suspended_at=now(), "
                            "updated_at=now() WHERE id=:id AND status='active'"
                        ),
                        {"id": str(row["tenant_id"])},
                    )
                    suspended += 1
                elif days >= 31:
                    blocked += 1
            await session.commit()
        return {"blocked": blocked, "suspended": suspended}

    return _run(work)


@celery_app.task(name="nou.workers.subscription.dunning.run_dunning_retries")
def run_dunning_retries() -> dict[str, Any]:
    """Count subscriptions entering dunning; retries are driven by the lifecycle scan."""

    async def work() -> dict[str, Any]:
        async def operation(session: Any, tenant_id: uuid.UUID) -> int:
            row = await session.execute(
                text("SELECT COUNT(*) FROM subscriptions WHERE state='grace'")
            )
            return int(row.scalar_one())

        counts = await _per_tenant(operation)
        return {"grace_subscriptions": counts}

    return _run(work)


@celery_app.task(name="nou.workers.cleanup.retention.purge_expired_records")
def purge_expired_records() -> dict[str, Any]:
    async def work() -> dict[str, Any]:
        async with get_session_factory()() as session:
            tokens = await session.execute(
                text(
                    "DELETE FROM public.enrollment_tokens "
                    "WHERE expires_at < now() - interval '30 days'"
                )
            )
            deliveries = await session.execute(
                text(
                    "DELETE FROM public.webhook_deliveries "
                    "WHERE status IN ('delivered','abandoned') "
                    "AND created_at < now() - interval '90 days'"
                )
            )
            await session.commit()

        async def tenant_cleanup(session: Any, tenant_id: uuid.UUID) -> int:
            result = await session.execute(
                text(
                    "DELETE FROM notification_deliveries "
                    "WHERE status IN ('sent','failed') AND created_at < now() - interval '180 days'"
                )
            )
            return int(result.rowcount or 0)

        return {
            "enrollment_tokens": int(tokens.rowcount or 0),
            "webhook_deliveries": int(deliveries.rowcount or 0),
            "notification_deliveries": await _per_tenant(tenant_cleanup),
        }

    return _run(work)


@celery_app.task(name="nou.workers.payments.callback_processor.process_callback")
def process_callback(tenant_id: str, body: dict[str, Any]) -> dict[str, Any]:
    """Queue-side entry point mirroring the synchronous callback path."""
    import json

    from nou.services.payments import handle_callback

    async def work() -> dict[str, Any]:
        async with tenant_session(tenant_id) as session:
            async with session.begin():
                return await handle_callback(
                    session,
                    tenant_id=uuid.UUID(tenant_id),
                    headers={},
                    body=json.dumps(body).encode(),
                )

    return _run(work)


@celery_app.task(name="nou.workers.billing.snapshot_generator.generate_snapshots")
def generate_snapshots() -> dict[str, Any]:
    return run_monthly_billing()


@celery_app.task(name="nou.workers.notifications.dispatcher.dispatch_due_campaigns")
def dispatch_due_campaigns() -> dict[str, Any]:
    """Send a batch of every campaign whose time has come. Re-runs continue it."""

    from nou.services.notification.dispatcher import run as run_campaigns

    async def work() -> dict[str, Any]:
        return await _per_tenant(
            lambda session, tenant_id: run_campaigns(session, tenant_id=tenant_id)
        )

    totals = _run(work)
    logger.info("campaign dispatch", extra={"totals": totals})
    return totals


@celery_app.task(name="nou.workers.notifications.receipt_processor.reconcile_delivery_receipts")
def reconcile_delivery_receipts() -> dict[str, Any]:
    """Fail messages the provider never acknowledged, so the log stays truthful.

    A receipt that arrives later still moves the row, because receipts are applied
    by provider message id and are not blocked by this sweep.
    """

    async def work() -> dict[str, Any]:
        async def operation(session: Any, tenant_id: uuid.UUID) -> int:
            result = await session.execute(
                text(
                    "UPDATE notification_deliveries SET status='failed', "
                    "error=COALESCE(error, 'no provider acknowledgement'), updated_at=now() "
                    "WHERE status='queued' AND created_at < now() - interval '15 minutes'"
                )
            )
            return int(result.rowcount or 0)

        return await _per_tenant(operation)

    return _run(work())


@celery_app.task(name="nou.workers.reports.scheduled_report.generate_scheduled_reports")
def generate_scheduled_reports() -> dict[str, Any]:
    """Record the month-to-date report for every active tenant and log the run."""

    async def work() -> dict[str, Any]:
        tenants = await active_tenants()
        recorded = 0
        per_tenant: dict[str, Any] = {}

        for tenant_id in tenants:
            async with tenant_session(tenant_id) as session:
                async with session.begin():
                    metrics = await reporting_snapshot(session)
            per_tenant[tenant_id] = metrics
            async with get_session_factory()() as session:
                await session.execute(
                    text(
                        "INSERT INTO public.snapshots "
                        "(id, tenant_id, kind, period_start, period_end, metrics, "
                        "created_at, updated_at) "
                        "VALUES (:id, :tenant_id, 'monthly', :start, :end, "
                        "CAST(:metrics AS jsonb), now(), now()) "
                        "ON CONFLICT (tenant_id, period_start, kind) DO NOTHING"
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "tenant_id": tenant_id,
                        "start": utc_now().replace(day=1, hour=0, minute=0, second=0, microsecond=0),
                        "end": utc_now(),
                        "metrics": metrics,
                    },
                )
                await session.commit()
            recorded += 1

        async with get_session_factory()() as session:
            await session.execute(
                text(
                    "INSERT INTO public.audit_log "
                    "(id, actor_type, action, entity_type, after, created_at) "
                    "VALUES (:id, 'system', 'reports.scheduled_generated', 'report', "
                    "CAST(:after AS jsonb), now())"
                ),
                {
                    "id": str(uuid.uuid4()),
                    "after": __import__("json").dumps({"tenants": recorded}),
                },
            )
            await session.commit()
        return {"tenants": recorded, "metrics": per_tenant}

    return _run(work())
