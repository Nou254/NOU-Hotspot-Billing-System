"""Shared model: ``public.platform_invoices``.

The declaration lives in :mod:`nou.models.tables`, which owns the single
SQLAlchemy metadata for the platform schema. This module is the per-table import
surface: ``from nou.models.shared.platform_invoice import PlatformInvoice``.

Specification: Chapter 21 §21.2–21.3.
"""

from __future__ import annotations

from nou.models.tables import PlatformInvoice

__all__ = ["PlatformInvoice"]
