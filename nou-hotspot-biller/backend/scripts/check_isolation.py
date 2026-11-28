"""Prove that a tenant session cannot reach another tenant's schema.

This is the executable form of the isolation claim (Chapter 4 §4.10). It:

1. lists two tenant schemas;
2. reads the first schema's own table as ``nou_app_tenant`` — must succeed;
3. reads the second schema from a session scoped to the first — must fail;
4. reads tenant data with no tenant ``search_path`` — must fail.

Exit code 0 means isolation holds. Any other code is a blocking defect. Each
scenario uses its own transaction, because a denied statement aborts one.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
for path in (str(BACKEND_ROOT / "src"), str(BACKEND_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import DBAPIError  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from nou.config import get_settings  # noqa: E402


async def _scenario(engine, *, role: str, search_path: str, statement: str) -> bool:
    """Run one statement as the tenant role. Returns True when it is denied."""
    try:
        async with engine.begin() as connection:
            await connection.execute(text(f"SET LOCAL ROLE {role}"))
            await connection.execute(text(f"SET LOCAL search_path TO {search_path}"))
            await connection.execute(text(statement))
        return False
    except DBAPIError as exc:
        print(f"    denied: {type(exc).__name__}")
        return True


async def main() -> int:
    settings = get_settings()
    engine = create_async_engine(settings.async_database_url, poolclass=NullPool)
    failures: list[str] = []
    try:
        async with engine.connect() as connection:
            schemas = (
                await connection.execute(
                    text(
                        "SELECT schema_name FROM information_schema.schemata "
                        "WHERE schema_name LIKE 'tenant_%' ORDER BY schema_name"
                    )
                )
            ).scalars().all()

        if len(schemas) < 2:
            print("need at least two tenant schemas; run `make seed` first")
            return 2

        first, second = schemas[0], schemas[1]
        print(f"checking {first} against {second}")

        own_denied = await _scenario(
            engine,
            role=settings.nou_tenant_role,
            search_path=f'"{first}", public',
            statement="SELECT COUNT(*) FROM subscribers",
        )
        if own_denied:
            failures.append("the tenant role cannot read its own schema")
        else:
            print("  own schema readable")

        other_denied = await _scenario(
            engine,
            role=settings.nou_tenant_role,
            search_path=f'"{first}", public',
            statement=f'SELECT COUNT(*) FROM "{second}".subscribers',
        )
        if not other_denied:
            failures.append(f"tenant role read {second}.subscribers — isolation broken")
        else:
            print("  other schema denied")

        unscoped_denied = await _scenario(
            engine,
            role=settings.nou_tenant_role,
            search_path="public",
            statement=f'SELECT COUNT(*) FROM "{second}".subscribers',
        )
        if not unscoped_denied:
            failures.append("tenant role read tenant data without a tenant search_path")
        else:
            print("  no-search_path access denied")
    finally:
        await engine.dispose()

    if failures:
        print("\nFAILED")
        for failure in failures:
            print(f"  ✗ {failure}")
        return 1
    print("\nisolation holds")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
