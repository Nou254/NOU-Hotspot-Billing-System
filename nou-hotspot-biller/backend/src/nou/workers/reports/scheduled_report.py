"""Celery tasks: scheduled report (reports queue).

Task bodies live in :mod:`nou.workers.tasks`; this module is the registered path
in ``celery_app.include`` and ``beat_schedule``.

Specification: Chapter 3 §3.9, Chapter 15 §15.3.
"""

from __future__ import annotations

from nou.workers.tasks import (
    generate_scheduled_reports,
)

__all__ = ["generate_scheduled_reports"]
