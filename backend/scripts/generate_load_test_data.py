"""Generate bulk subscribers and payments for load testing.

Deterministic and idempotent: the MSISDN encodes the sequence number, so
re-running with the same ``--count`` creates nothing new. Run it against an
environment that is already migrated and seeded.

    python backend/scripts/generate_load_test_data.py --count 500
    python backend/scripts/generate_load_test_data.py --count 500 --tenant safarinet

Every generated subscriber gets an active subscription and one succeeded
payment, which is the shape the reporting and reconciliation queries exercise.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import uuid
from datetime import timedelta
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
for path in (str(BACKEND_ROOT / "src"), str(BACKEND_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from nou.config import get_settings  # noqa: E402
from nou.core.tenant_session import tenant_session  # noqa: E402
from nou.utils.time import add_months, utc_now  # noqa: E402

NAMESPACE = uuid.UUID("b6f7f0f5-8a2a-4e2a-9d0f-6d8f1c3a2b11")


def msisdn_for(index: int) -> str:
    # +2547XXXXXXXX — the 700 000 000 range is reserved for load data.
    return f"+2547{index:08d}"


async def tenants(subdomain: str | None) -> list[tuple[str, str]]:
    engine = create_async_engine(get_settings().async_database_url, poolclass=NullPool)
    try:
        async with engine.connect() as connection:
            query = "SELECT id, subdomain FROM public.tenants WHERE status='active'"
            params: dict[str, str] = {}
            if subdomain:
                query += " AND subdomain = :slug"
                params["slug"] = subdomain
            rows = (await connection.execute(text(query), params)).all()
        return [(str(row[0]), str(row[1])) for row in rows]
    finally:
        await engine.dispose()


async def generate(tenant_id: str, slug: str, count: int) -> dict[str, int]:
    created = 0
    now = utc_now()
    async with tenant_session(tenant_id) as session:
        async with session.begin():
            version = (
                await session.execute(
                    text(
                        "SELECT v.id, v.price_minor, v.billing_period_months FROM package_versions v "
                        "JOIN packages p ON p.id = v.package_id WHERE p.is_active "
                        "ORDER BY v.price_minor LIMIT 1"
                    )
                )
            ).mappings().first()
            if version is None:
                return {"created": 0, "reason": "no package"}

            channel = (
                await session.execute(
                    text(
                        "SELECT id FROM payment_channels WHERE status='verified' "
                        "ORDER BY is_default DESC LIMIT 1"
                    )
                )
            ).scalar_one_or_none()

            for index in range(1, count + 1):
                msisdn = msisdn_for(index)
                subscriber_id = uuid.uuid5(NAMESPACE, f"{slug}:load:{index}")
                inserted = await session.execute(
                    text(
                        "INSERT INTO subscribers (id, msisdn, name, status, created_at, updated_at) "
                        "VALUES (:id, :msisdn, :name, 'active', now(), now()) "
                        "ON CONFLICT (msisdn) DO NOTHING RETURNING id"
                    ),
                    {"id": str(subscriber_id), "msisdn": msisdn, "name": f"Load {index}"},
                )
                if inserted.first() is None:
                    continue
                created += 1
                subscription_id = uuid.uuid5(NAMESPACE, f"{slug}:load:{index}:sub")
                await session.execute(
                    text(
                        "INSERT INTO subscriptions (id, subscriber_id, package_version_id, state, "
                        "current_period_start, current_period_end, auto_renew, renewal_count, "
                        "created_at, updated_at) VALUES (:id, :subscriber_id, :version_id, 'active', "
                        ":start, :end, true, 1, now(), now())"
                    ),
                    {
                        "id": str(subscription_id),
                        "subscriber_id": str(subscriber_id),
                        "version_id": str(version["id"]),
                        "start": now - timedelta(days=5),
                        "end": add_months(now - timedelta(days=5), int(version["billing_period_months"])),
                    },
                )
                await session.execute(
                    text(
                        "INSERT INTO payment_transactions (id, subscriber_id, subscription_id, "
                        "package_version_id, channel_id, amount_minor, currency, phone, status, "
                        "provider, provider_txn_id, account_reference, idempotency_key, initiated_at, "
                        "verified_at, raw_callback, created_at, updated_at) VALUES (:id, :subscriber_id, "
                        ":subscription_id, :version_id, :channel_id, :amount, 'KES', :phone, 'succeeded', "
                        "'load', :txn, :reference, :key, :initiated, :verified, '{}'::jsonb, now(), now()) "
                        "ON CONFLICT (provider, provider_txn_id) DO NOTHING"
                    ),
                    {
                        "id": str(uuid.uuid5(NAMESPACE, f"{slug}:load:{index}:pay")),
                        "subscriber_id": str(subscriber_id),
                        "subscription_id": str(subscription_id),
                        "version_id": str(version["id"]),
                        "channel_id": str(channel) if channel else None,
                        "amount": int(version["price_minor"]),
                        "phone": msisdn,
                        "txn": f"LOAD-{slug.upper()}-{index:08d}",
                        "reference": f"LOAD{index:08d}",
                        "key": f"load-{slug}-{index}",
                        "initiated": now - timedelta(days=5),
                        "verified": now - timedelta(days=5) + timedelta(seconds=30),
                    },
                )
    return {"created": created}


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=100, help="subscribers per tenant")
    parser.add_argument("--tenant", default=None, help="limit to one subdomain")
    args = parser.parse_args()
    if args.count < 1 or args.count > 50_000:
        parser.error("--count must be between 1 and 50000")

    total = 0
    for tenant_id, slug in await tenants(args.tenant):
        result = await generate(tenant_id, slug, args.count)
        total += result["created"]
        print(f"  {slug}: {result}")
    print(f"created {total} subscribers")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
