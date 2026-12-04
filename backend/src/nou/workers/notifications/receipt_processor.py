"""Celery tasks: receipt processor (notifications queue).

Task bodies live in :mod:`nou.workers.tasks`; this module is the registered path
in ``celery_app.include`` and ``beat_schedule``.

Specification: Chapter 3 §3.9, Chapter 13 §13.5.
"""

from __future__ import annotations

from nou.workers.tasks import (
    reconcile_delivery_receipts,
)

__all__ = ["reconcile_delivery_receipts"]
