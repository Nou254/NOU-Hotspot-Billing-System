"""Initial schema — the whole model, applied to one target at a time.

One revision serves both migration targets. ``alembic/env.py`` sets
``TENANT_SCHEMA`` for a tenant run, and this revision then creates only the
tenant tables, unqualified, inside that schema's ``search_path``. Without
``TENANT_SCHEMA`` it creates the shared tables in ``public`` and ``platform``.

The table objects come from ``Base.metadata`` rather than being re-declared
here: a column that exists in the model but not the migration is exactly the
drift the contract tests are meant to catch, and this removes the chance of it.

Revision ID: 0001_initial
Revises:
"""

from __future__ import annotations

import os
from typing import Any

from alembic import op

from nou.models import SHARED_TABLES, TENANT_TABLES, Base

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None


def _selected_tables() -> list[Any]:
    metadata = Base.metadata
    if os.environ.get("TENANT_SCHEMA"):
        return [metadata.tables[name] for name in TENANT_TABLES]
    # All shared tables live in ``public`` (the default search path for the
    # shared run); the ``platform`` schema is created for future use. The model
    # is schema-agnostic, so metadata keys are unqualified.
    return [metadata.tables[name] for name in SHARED_TABLES]


def upgrade() -> None:
    # ``platform`` holds shared operational tables; ``public`` always exists.
    op.execute("CREATE SCHEMA IF NOT EXISTS platform")
    Base.metadata.create_all(
        bind=op.get_bind(), tables=_selected_tables(), checkfirst=True
    )

    if not os.environ.get("TENANT_SCHEMA"):
        # Tenant sessions read the filtered views only. The role never receives
        # write rights on shared tables.
        op.execute("GRANT USAGE ON SCHEMA platform TO nou_app_platform")
        op.execute(
            "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public "
            "TO nou_app_platform"
        )
        op.execute(
            "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA platform "
            "TO nou_app_platform"
        )
        op.execute(
            "GRANT SELECT ON public.tenants, public.plans, public.notification_templates "
            "TO nou_app_tenant"
        )


def downgrade() -> None:
    Base.metadata.drop_all(
        bind=op.get_bind(), tables=_selected_tables(), checkfirst=True
    )
