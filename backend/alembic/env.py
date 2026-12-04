"""Alembic environment.

Two migration targets share this environment (system requirements §2.6):

- ``shared`` — ``public`` and ``platform`` schemas, applied once.
- ``tenant`` — the same migration set applied to every ``tenant_<uuid>`` schema
  by ``scripts/migrate_tenants.py``. The runner sets ``TENANT_SCHEMA`` so the
  version table and ``search_path`` are scoped to one schema.

Every migration is reversible and idempotent. No migration may modify data
without a preceding backup.

Specification: Chapter 4 §4.6, Chapter 21 §21.12.
"""

from __future__ import annotations

import asyncio
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from nou.config import get_settings
from nou.models import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
database_url = os.environ.get("DATABASE_URL", settings.async_database_url)

target_metadata = Base.metadata

tenant_schema = os.environ.get("TENANT_SCHEMA")
is_tenant_run = bool(tenant_schema)


def include_object(
    obj: object, name: str | None, type_: str, reflected: bool, compare_to: object
) -> bool:
    """Keep each migration run scoped to its target schema."""
    if type_ != "table" or name is None:
        return True
    schema = getattr(obj, "schema", None)
    if is_tenant_run:
        return schema in (None, tenant_schema)
    return schema in (None, "public", "platform")


def run_migrations_offline() -> None:
    """Emit SQL without a database connection (used for review and dry runs)."""
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_schemas=True,
        include_object=include_object,
        version_table_schema=tenant_schema,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_schemas=True,
        include_object=include_object,
        version_table_schema=tenant_schema,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    # The URL is used directly: configparser would treat "%" in a password as
    # interpolation, and alembic.ini deliberately holds no URL.
    #
    # The tenant search path is a connection setting, not a ``SET`` statement:
    # a statement would open an implicit transaction before Alembic starts its
    # own, Alembic would treat that as an external transaction, and the whole
    # migration would be rolled back when the connection closed.
    connect_args: dict[str, object] = {}
    if tenant_schema:
        connect_args["server_settings"] = {
            "search_path": f'"{tenant_schema}", public',
        }
    connectable = create_async_engine(
        database_url, poolclass=pool.NullPool, connect_args=connect_args
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
