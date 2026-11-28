"""Celery application, the six queues, and the schedule.

Queue separation is a correctness requirement, not tuning: a provisioning
backlog must never delay payment callbacks (system requirements §3.2).

Queues: ``billing``, ``payments``, ``provisioning``, ``notifications``,
``reports``, ``cleanup``.

Specification: Chapter 3 §3.9, Chapter 8 §8.3, Chapter 13, Chapter 16.
"""

from __future__ import annotations

from celery import Celery
from celery.schedules import crontab
from kombu import Exchange, Queue

from nou.config import get_settings

settings = get_settings()

celery_app = Celery(
    "nou",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "nou.workers.tasks",
        "nou.workers.payments.callback_processor",
        "nou.workers.payments.verification",
        "nou.workers.payments.reconciliation",
        "nou.workers.provisioning.dispatcher",
        "nou.workers.provisioning.retry_scheduler",
        "nou.workers.provisioning.expiry_scanner",
        "nou.workers.notifications.dispatcher",
        "nou.workers.notifications.reminder_scheduler",
        "nou.workers.notifications.receipt_processor",
        "nou.workers.billing.snapshot_generator",
        "nou.workers.billing.invoice_generator",
        "nou.workers.subscription.timer",
        "nou.workers.subscription.dunning",
        "nou.workers.reports.scheduled_report",
        "nou.workers.cleanup.retention",
    ],
)

default_exchange = Exchange("nou", type="direct")

# Priority order matters: payments is the critical queue.
QUEUE_DEFINITIONS: tuple[tuple[str, int], ...] = (
    ("payments", 0),
    ("provisioning", 1),
    ("billing", 2),
    ("notifications", 3),
    ("reports", 4),
    ("cleanup", 5),
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone=settings.billing_timezone,
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=500,
    broker_connection_retry_on_startup=True,
    result_expires=86_400,
    task_default_queue="notifications",
    task_default_exchange="nou",
    task_default_routing_key="notifications",
    task_queues=tuple(
        Queue(
            name,
            exchange=default_exchange,
            routing_key=name,
            queue_arguments={"x-max-priority": 10},
            priority=priority,
        )
        for name, priority in QUEUE_DEFINITIONS
    ),
    task_routes={
        "nou.workers.payments.*": {"queue": "payments", "routing_key": "payments"},
        "nou.workers.provisioning.*": {"queue": "provisioning", "routing_key": "provisioning"},
        "nou.workers.billing.*": {"queue": "billing", "routing_key": "billing"},
        "nou.workers.notifications.*": {"queue": "notifications", "routing_key": "notifications"},
        "nou.workers.subscription.*": {"queue": "billing", "routing_key": "billing"},
        "nou.workers.reports.*": {"queue": "reports", "routing_key": "reports"},
        "nou.workers.cleanup.*": {"queue": "cleanup", "routing_key": "cleanup"},
    },
    # Every task has a bounded runtime. No unbounded tasks are permitted.
    task_soft_time_limit=300,
    task_time_limit=360,
    # Retry policy is declared, not improvised at runtime.
    task_default_retry_delay=30,
    task_default_max_retries=5,
    beat_schedule={
        # Subscription timer: expiry → grace, grace → suspended (60s).
        "subscription-timer": {
            "task": "nou.workers.subscription.timer.scan_due_subscriptions",
            "schedule": 60.0,
            "options": {"queue": "billing", "expires": 55},
        },
        # Provisioning dispatch is driven by agent sync, but a sweep covers
        # commands whose router has reconnected.
        "provisioning-dispatch-sweep": {
            "task": "nou.workers.provisioning.dispatcher.dispatch_ready_commands",
            "schedule": 30.0,
            "options": {"queue": "provisioning", "expires": 25},
        },
        "provisioning-retry-due": {
            "task": "nou.workers.provisioning.retry_scheduler.requeue_due_commands",
            "schedule": 60.0,
            "options": {"queue": "provisioning", "expires": 55},
        },
        "provisioning-expiry": {
            "task": "nou.workers.provisioning.expiry_scanner.expire_stale_commands",
            "schedule": crontab(minute="*/15"),
            "options": {"queue": "provisioning"},
        },
        # Payment verification retries and nightly reconciliation.
        "payment-verification-sweep": {
            "task": "nou.workers.payments.verification.verify_pending_payments",
            "schedule": 120.0,
            "options": {"queue": "payments", "expires": 110},
        },
        "nightly-reconciliation": {
            "task": "nou.workers.payments.reconciliation.reconcile_settlements",
            "schedule": crontab(hour=1, minute=30),
            "options": {"queue": "payments"},
        },
        # Reminders are scheduled per subscription, but this sweep catches
        # missed schedule entries after an outage.
        "reminder-sweep": {
            "task": "nou.workers.notifications.reminder_scheduler.sweep_due_reminders",
            "schedule": crontab(minute="*/10"),
            "options": {"queue": "notifications"},
        },
        # Month-end billing run: snapshots, fee entries, invoices, issue.
        "monthly-billing-run": {
            "task": "nou.workers.billing.invoice_generator.run_monthly_billing",
            "schedule": crontab(hour=2, minute=0, day_of_month=1),
            "options": {"queue": "billing"},
        },
        # Daily enforcement evaluation (Day 31 / Day 60) and dunning.
        "enforcement-evaluation": {
            "task": "nou.workers.billing.invoice_generator.evaluate_enforcement",
            "schedule": crontab(hour=3, minute=0),
            "options": {"queue": "billing"},
        },
        "dunning-sweep": {
            "task": "nou.workers.subscription.dunning.run_dunning_retries",
            "schedule": crontab(minute="*/30"),
            "options": {"queue": "billing"},
        },
        # Retention: expired tokens, processed callbacks, operational records.
        "retention-cleanup": {
            "task": "nou.workers.cleanup.retention.purge_expired_records",
            "schedule": crontab(hour=4, minute=0, day_of_week=0),
            "options": {"queue": "cleanup"},
        },
    },
)

if settings.celery_task_always_eager:
    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = True
