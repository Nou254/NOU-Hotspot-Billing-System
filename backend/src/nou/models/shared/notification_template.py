"""Shared model: ``public.notification_templates``.

The declaration lives in :mod:`nou.models.tables`, which owns the single
SQLAlchemy metadata for the platform schema. This module is the per-table import
surface: ``from nou.models.shared.notification_template import NotificationTemplate``.

Specification: Chapter 21 §21.2–21.3.
"""

from __future__ import annotations

from nou.models.tables import NotificationTemplate

__all__ = ["NotificationTemplate"]
