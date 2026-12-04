"""Model package.

``Base`` is re-exported for Alembic; every table lives in
:mod:`nou.models.tables` so the metadata is complete in one import. The
per-table modules in ``models/shared`` and ``models/tenant`` are documentation
stubs kept for navigation; this module is authoritative.
"""

from __future__ import annotations

from nou.core.database import Base, TimestampMixin
from nou.models.tables import *  # noqa: F403
from nou.models.tables import SHARED_TABLES, TENANT_TABLES, __all__ as _table_exports

__all__ = ["Base", "TimestampMixin", "SHARED_TABLES", "TENANT_TABLES", *_table_exports]
