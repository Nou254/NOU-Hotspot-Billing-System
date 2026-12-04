"""Celery tasks: reminder scheduler (notifications queue).

Task bodies live in :mod:`nou.workers.tasks`, which is the only module that
declares them. This module is the registered path in ``celery_app.include`` and
in ``beat_schedule``, so importing it is what makes the task routable.

Specification: Chapter 3 §3.9, Chapter 21.
"""

from __future__ import annotations

from nou.workers.tasks import (
    sweep_due_reminders,
)

__all__ = ["sweep_due_reminders"]
