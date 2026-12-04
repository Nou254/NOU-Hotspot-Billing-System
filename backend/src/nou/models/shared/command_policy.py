"""Shared model: ``public.command_policies``.

The declaration lives in :mod:`nou.models.tables`, which owns the single
SQLAlchemy metadata for the platform schema. This module is the per-table import
surface: ``from nou.models.shared.command_policy import CommandPolicy``.

Specification: Chapter 21 §21.2–21.3.
"""

from __future__ import annotations

from nou.models.tables import CommandPolicy

__all__ = ["CommandPolicy"]
