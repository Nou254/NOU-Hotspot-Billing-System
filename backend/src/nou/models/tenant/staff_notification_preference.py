"""Tenant model: ``staff_notification_preferences`` in every tenant schema.

The declaration lives in :mod:`nou.models.tables`; the table is created inside
each ``tenant_<uuid>`` schema by the tenant migration runner. Import it from
here to keep the dependency on the metadata module explicit.

Specification: Chapter 21 §21.2–21.3.
"""

from __future__ import annotations

from nou.models.tables import StaffNotificationPreference

__all__ = ["StaffNotificationPreference"]
