"""Apply tenant migrations to every tenant schema.

Each tenant schema is migrated independently and records its own version in
``tenant_<uuid>.alembic_version``. A new tenant is created by onboarding, which
calls :func:`migrate_schema` before the first request is served.

Usage::

    python backend/scripts/migrate_tenants.py                # upgrade head
    python backend/scripts/migrate_tenants.py --downgrade -1 # roll back one
    python backend/scripts/migrate_tenants.py --tenant safarinet
    python backend/scripts/migrate_tenants.py --check        # print revisions
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = BACKEND_ROOT / "src"
for path in (str(SRC_ROOT), str(BACKEND_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from nou.config import get_settings  # noqa: E402
from nou.core.tenant_session import tenant_schema_name  # noqa: E402

ALEMBIC_INI = BACKEND_ROOT / "alembic.ini"
TENANT_GRANTS = (
    "GRANT USAGE ON SCHEMA {schema} TO nou_app_tenant",
    "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {schema} TO nou_app_tenant",
    "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA {schema} TO nou_app_tenant",
    "ALTER DEFAULT PRIVILEGES IN SCHEMA {schema} "
    "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO nou_app_tenant",
    "ALTER DEFAULT PRIVILEGES IN SCHEMA {schema} "
    "GRANT USAGE, SELECT ON SEQUENCES TO nou_app_tenant",
)


def _alembic_config(schema: str) -> Config:
    settings = get_settings()
    os.environ["TENANT_SCHEMA"] = schema
    os.environ["DATABASE_URL"] = settings.async_database_url
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    return config


def migrate_schema(schema: str, *, revision: str = "head", downgrade: bool = False) -> None:
    """Run Alembic for one schema. Blocking: call it in a worker thread."""
    config = _alembic_config(schema)
    try:
        if downgrade:
            command.downgrade(config, revision)
        else:
            command.upgrade(config, revision)
    finally:
        os.environ.pop("TENANT_SCHEMA", None)


async def _list_tenants(subdomain: str | None) -> list[tuple[str, str, str]]:
    settings = get_settings()
    engine = create_async_engine(settings.async_database_url, poolclass=NullPool)
    try:
        async with engine.connect() as connection:
            query = "SELECT id, subdomain, status FROM public.tenants"
            params: dict[str, str] = {}
            if subdomain:
                query += " WHERE subdomain = :subdomain OR id::text = :subdomain"
                params["subdomain"] = subdomain
            query += " ORDER BY subdomain"
            rows = (await connection.execute(text(query), params)).all()
        return [(str(row[0]), str(row[1]), str(row[2])) for row in rows]
    finally:
        await engine.dispose()


async def _ensure_schema(schema: str) -> None:
    settings = get_settings()
    engine = create_async_engine(settings.async_database_url, poolclass=NullPool)
    statements = [f'CREATE SCHEMA IF NOT EXISTS "{schema}"'] + [
        grant.format(schema=f'"{schema}"') for grant in TENANT_GRANTS
    ]
    try:
        async with engine.begin() as connection:
            for statement in statements:
                await connection.execute(text(statement))
    finally:
        await engine.dispose()


async def _current_revision(schema: str) -> str:
    settings = get_settings()
    engine = create_async_engine(settings.async_database_url, poolclass=NullPool)
    try:
        async with engine.connect() as connection:
            result = await connection.execute(
                text(f'SELECT version_num FROM "{schema}".alembic_version')
            )
            row = result.first()
        return str(row[0]) if row else "none"
    except Exception:
        return "none"
    finally:
        await engine.dispose()


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant", help="subdomain or UUID (default: all tenants)")
    parser.add_argument("--downgrade", nargs="?", const="-1", default=None,
                        help="downgrade instead of upgrade; value is a revision")
    parser.add_argument("--check", action="store_true", help="print current revisions")
    args = parser.parse_args()

    tenants = await _list_tenants(args.tenant)
    if not tenants:
        print("no tenants found", file=sys.stderr)
        return 1

    failures = 0
    for tenant_id, subdomain, status in tenants:
        schema = tenant_schema_name(tenant_id)
        if args.check:
            print(f"{subdomain:<24} {schema:<44} {await _current_revision(schema)}")
            continue
        print(f"  {subdomain} ({schema}, {status})")
        try:
            await _ensure_schema(schema)
            await asyncio.to_thread(
                migrate_schema,
                schema,
                revision=args.downgrade or "head",
                downgrade=args.downgrade is not None,
            )
            await _ensure_schema(schema)
        except Exception as exc:  # noqa: BLE001 - the runner reports and continues
            failures += 1
            print(f"  failed: {exc}", file=sys.stderr)

    if args.check:
        return 0
    print(f"done: {len(tenants) - failures}/{len(tenants)} tenant schemas at head")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
