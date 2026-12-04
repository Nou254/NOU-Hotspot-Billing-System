"""Move a tenant's billing clock forward for lifecycle verification.

Time travel rewrites the *data*, never the system clock: subscription periods,
grace deadlines, suspension dates and payment timestamps are shifted back by
the requested number of days. Running ``--scan`` afterwards exercises expiry,
grace and suspension exactly as the scheduler would.

    python backend/scripts/time_travel.py --days 7 --tenant safarinet --scan
    python backend/scripts/time_travel.py --days -3 --tenant safarinet   # rewind
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
for path in (str(BACKEND_ROOT / "src"), str(BACKEND_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from nou.config import get_settings  # noqa: E402
from nou.core.tenant_session import tenant_schema_name, tenant_session  # noqa: E402
from nou.services.lifecycle import scan_tenant  # noqa: E402

SHIFTS = (
    ("subscriptions", ("current_period_start", "current_period_end", "grace_ends_at",
                       "suspended_at", "ended_at", "next_reminder_at")),
    ("payment_transactions", ("initiated_at", "verified_at")),
    ("provisioning_commands", ("dispatched_at", "applied_at", "expires_at")),
    ("notification_deliveries", ("sent_at",)),
    ("reminder_delivery_log", ("sent_at",)),
    ("state_transitions", ("occurred_at",)),
)


async def _tenant_id(subdomain: str) -> str:
    engine = create_async_engine(get_settings().async_database_url, poolclass=NullPool)
    try:
        async with engine.connect() as connection:
            row = (
                await connection.execute(
                    text("SELECT id FROM public.tenants WHERE subdomain = :slug"),
                    {"slug": subdomain},
                )
            ).first()
    finally:
        await engine.dispose()
    if row is None:
        raise SystemExit(f"unknown tenant {subdomain!r}")
    return str(row[0])


async def run(subdomain: str, days: int, *, scan: bool) -> int:
    tenant_id = await _tenant_id(subdomain)
    interval = f"{abs(days)} days"
    direction = "-" if days > 0 else "+"  # moving time forward = shifting data back
    async with tenant_session(tenant_id) as session:
        async with session.begin():
            for table, columns in SHIFTS:
                assignments = ", ".join(
                    f"{column} = {column} {direction} interval '{interval}'"
                    for column in columns
                )
                await session.execute(
                    text(f"UPDATE {table} SET {assignments} WHERE {columns[0]} IS NOT NULL")
                )
            print(f"shifted {tenant_schema_name(tenant_id)} by {days:+d} days")

    if scan:
        async with tenant_session(tenant_id) as session:
            async with session.begin():
                counts = await scan_tenant(session, tenant_id=__import__("uuid").UUID(tenant_id))
        print("lifecycle scan:", counts)
    return 0


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, required=True, help="days to move forward (negative rewinds)")
    parser.add_argument("--tenant", default="safarinet")
    parser.add_argument("--scan", action="store_true", help="run the lifecycle scan afterwards")
    args = parser.parse_args()
    return await run(args.tenant, args.days, scan=args.scan)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
