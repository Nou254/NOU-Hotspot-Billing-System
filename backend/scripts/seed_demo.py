"""Seed a demo tenant with realistic data.

Running this gives every screen something to show: one ISP tenant, a package
catalogue, payment channels, routers, subscribers in every lifecycle state,
payments, sessions, notification history and platform invoices.

Idempotent: if the demo tenant already exists nothing is created twice.

Usage (from ``backend/``):

    ../.venv/Scripts/python.exe scripts/seed_demo.py
"""

from __future__ import annotations

import asyncio
import json
import random
import sys
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sqlalchemy import text

from nou.core.database import get_session_factory
from nou.core.errors import NouError
from nou.core.tenant_session import tenant_session
from nou.services.onboarding import signup_tenant

TENANT_SLUG = "safarinet"
OWNER_EMAIL = "owner@safarinet.co.ke"
OWNER_PASSWORD = "Demo1234!"  # noqa: S105 - the demo credential, not a real secret
NOW = datetime.now(UTC)

random.seed(20261129)


def days(value: int) -> datetime:
    return NOW + timedelta(days=value)


async def ensure_plans() -> None:
    async with get_session_factory()() as session:  # noqa: SIM117
        async with session.begin():
            for code, name, monthly, per_sub, included, ceiling in [
                ("starter", "Starter", 990_000, 850, 100, 1_000),
                ("growth", "Growth", 2_500_000, 700, 500, 5_000),
            ]:
                await session.execute(
                    text(
                        "INSERT INTO public.plans (id, code, name, monthly_fee_minor, "
                        "per_subscriber_fee_minor, included_subscribers, max_subscribers, "
                        "features, is_active, created_at, updated_at) "
                        "VALUES (:id,:code,:name,:monthly,:per,:included,:ceiling,"
                        "'{}'::jsonb,true,now(),now()) ON CONFLICT (code) DO NOTHING"
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "code": code,
                        "name": name,
                        "monthly": monthly,
                        "per": per_sub,
                        "included": included,
                        "ceiling": ceiling,
                    },
                )


async def ensure_tenant() -> uuid.UUID:
    async with get_session_factory()() as session:
        row = (
            await session.execute(
                text("SELECT id FROM public.tenants WHERE subdomain = :slug"),
                {"slug": TENANT_SLUG},
            )
        ).scalar_one_or_none()
    if row:
        return uuid.UUID(str(row))
    created = await signup_tenant(
        organisation="SafariNet ISP",
        subdomain=TENANT_SLUG,
        email=OWNER_EMAIL,
        phone="+254700000001",
        owner_name="Amina Wanjiru",
        password=OWNER_PASSWORD,
        plan_code="starter",
    )
    return uuid.UUID(str(created["tenant_id"]))


async def seed_tenant(tenant_id: uuid.UUID) -> None:
    async with tenant_session(tenant_id) as session:
        existing = (
            await session.execute(text("SELECT COUNT(*) FROM subscribers"))
        ).scalar_one()
        if existing:
            print(f"tenant already has {existing} subscribers; nothing to do")
            return

        zone_id, site_id = uuid.uuid4(), uuid.uuid4()
        await session.execute(
            text(
                "INSERT INTO zones (id, name, description, is_active, created_at, updated_at) "
                "VALUES (:id, 'Nairobi West', 'Demo zone', true, now(), now())"
            ),
            {"id": str(zone_id)},
        )
        await session.execute(
            text(
                "INSERT INTO sites (id, zone_id, name, address, is_active, created_at, updated_at) "
                "VALUES (:id, :zone, 'Kilimani POP', 'Kilimani, Nairobi', true, now(), now())"
            ),
            {"id": str(site_id), "zone": str(zone_id)},
        )

        # ── packages ───────────────────────────────────────────────────────
        package_ids: list[tuple[uuid.UUID, uuid.UUID, str, int]] = []
        catalogue = [
            ("STARTER-20", "Starter 20Mbps", 29_900, 20_000, 1, None),
            ("PREMIUM-100", "Premium 100Mbps", 49_900, 100_000, 2, None),
            ("BUSINESS-500", "Business 500Mbps", 149_900, 500_000, 1, 500_000),
        ]
        for code, name, price, down, months, cap in catalogue:
            package_id, version_id = uuid.uuid4(), uuid.uuid4()
            await session.execute(
                text(
                    "INSERT INTO packages (id, code, name, description, price_minor, "
                    "billing_period_months, data_cap_mb, speed_down_kbps, speed_up_kbps, "
                    "device_limit, grace_hours, is_active, current_version_id, "
                    "created_at, updated_at) "
                    "VALUES (:id,:code,:name,:description,:price,:months,:cap,:down,:up,3,72,true,"
                    ":version,now(),now())"
                ),
                {
                    "id": str(package_id),
                    "code": code,
                    "name": name,
                    "description": f"{name} on the SafariNet network",
                    "price": price,
                    "months": months,
                    "cap": cap,
                    "down": down,
                    "up": max(2_000, down // 4),
                    "version": str(version_id),
                },
            )
            await session.execute(
                text(
                    "INSERT INTO package_versions (id, package_id, version, name, price_minor, "
                    "billing_period_months, data_cap_mb, speed_down_kbps, speed_up_kbps, "
                    "device_limit, grace_hours, effective_from, created_at, updated_at) "
                    "VALUES (:id,:package,1,:name,:price,:months,:cap,:down,:up,3,72,"
                    "now() - interval '30 days', now(), now())"
                ),
                {
                    "id": str(version_id),
                    "package": str(package_id),
                    "name": name,
                    "price": price,
                    "months": months,
                    "cap": cap,
                    "down": down,
                    "up": max(2_000, down // 4),
                },
            )
            package_ids.append((package_id, version_id, name, price))

        # ── payment channels ───────────────────────────────────────────────
        channel_ids: list[uuid.UUID] = []
        for kind, display, shortcode, default in [
            ("mpesa_paybill", "M-Pesa Paybill", "174379", True),
            ("mpesa_till", "M-Pesa Till", "400200", False),
            ("cash", "Cash at the shop", None, False),
        ]:
            channel_id = uuid.uuid4()
            channel_ids.append(channel_id)
            await session.execute(
                text(
                    "INSERT INTO payment_channels (id, kind, display_name, shortcode, status, "
                    "verified_at, is_default, created_at, updated_at) "
                    "VALUES (:id,:kind,:display,:shortcode,'verified',now(),:default,now(),now())"
                ),
                {
                    "id": str(channel_id),
                    "kind": kind,
                    "display": display,
                    "shortcode": shortcode,
                    "default": default,
                },
            )
        mpesa_channel = channel_ids[0]

        # ── routers ────────────────────────────────────────────────────────
        router_ids: list[uuid.UUID] = []
        for name, serial, status in [
            ("Kilimani-01", "RB5009-0001", "online"),
            ("Kilimani-02", "RB5009-0002", "offline"),
        ]:
            router_id = uuid.uuid4()
            router_ids.append(router_id)
            await session.execute(
                text(
                    "INSERT INTO routers (id, site_id, name, serial_number, model, status, "
                    "firmware_version, last_seen_at, enrolled_at, created_at, updated_at) "
                    "VALUES (:id,:site,:name,:serial,'MikroTik RB5009',:status,'7.16.1',"
                    ":seen, now() - interval '20 days', now(), now())"
                ),
                {
                    "id": str(router_id),
                    "site": str(site_id),
                    "name": name,
                    "serial": serial,
                    "status": status,
                    "seen": NOW - timedelta(minutes=3 if status == "online" else 400),
                },
            )

        # ── subscribers, subscriptions, payments, sessions ────────────────
        people = [
            ("Jamila Otieno", "Jamila"),
            ("Peter Mwangi", "Peter"),
            ("Grace Achieng", "Grace"),
            ("Daniel Kiptoo", "Daniel"),
            ("Faith Njeri", "Faith"),
            ("Brian Odhiambo", "Brian"),
            ("Mercy Wambui", "Mercy"),
            ("Samuel Mutua", "Samuel"),
            ("Alice Chebet", "Alice"),
            ("Kevin Ochieng", "Kevin"),
            ("Lucy Nyambura", "Lucy"),
            ("Victor Kariuki", "Victor"),
        ]
        states = ["active"] * 7 + ["grace"] * 2 + ["suspended"] * 2 + ["pending_payment"]
        forbidden = {"suspended", "ended"}

        for index, ((full_name, _), state) in enumerate(zip(people, states, strict=True)):
            subscriber_id = uuid.uuid4()
            msisdn = f"2547{12000000 + index * 111111:08d}"
            await session.execute(
                text(
                    "INSERT INTO subscribers (id, msisdn, name, email, status, zone_id, "
                    "marketing_opt_in, last_seen_at, created_at, updated_at) "
                    "VALUES (:id,:msisdn,:name,:email,'active',:zone,true,:seen,"
                    ":created, now())"
                ),
                {
                    "id": str(subscriber_id),
                    "msisdn": msisdn,
                    "name": full_name,
                    "email": f"{full_name.split()[0].lower()}@example.com",
                    "zone": str(zone_id),
                    "seen": NOW - timedelta(hours=index % 5),
                    "created": days(-40 - index),
                },
            )
            await session.execute(
                text(
                    "INSERT INTO notification_preferences (id, subscriber_id, channel, enabled, "
                    "quiet_hours, created_at, updated_at) "
                    "VALUES (:id,:sub,:channel,:enabled,'{}'::jsonb,now(),now())"
                ),
                {
                    "id": str(uuid.uuid4()),
                    "sub": str(subscriber_id),
                    "channel": "sms",
                    "enabled": index % 3 != 0,
                },
            )

            _, version_id, package_name, price = package_ids[index % len(package_ids)]
            subscription_id = uuid.uuid4()
            period_start = days(-(index % 20) - 2)
            period_end = period_start + timedelta(days=30)
            subscription_state = "grace" if state == "grace" else state
            if subscription_state == "suspended":
                subscription_state = "suspended"
            await session.execute(
                text(
                    "INSERT INTO subscriptions (id, subscriber_id, package_version_id, router_id, "
                    "state, current_period_start, current_period_end, grace_ends_at, suspended_at, "
                    "auto_renew, renewal_count, created_at, updated_at) "
                    "VALUES (:id,:sub,:version,:router,:state,:start,:end,:grace,:suspended,"
                    ":auto,0,:created,now())"
                ),
                {
                    "id": str(subscription_id),
                    "sub": str(subscriber_id),
                    "version": str(version_id),
                    "router": str(router_ids[index % len(router_ids)]),
                    "state": subscription_state,
                    "start": period_start,
                    "end": period_end,
                    "grace": period_end + timedelta(hours=72)
                    if subscription_state == "grace"
                    else None,
                    "suspended": period_end + timedelta(hours=73)
                    if subscription_state == "suspended"
                    else None,
                    "auto": index % 2 == 0,
                    "created": period_start,
                },
            )

            if index < 6:
                await session.execute(
                    text(
                        "INSERT INTO payment_mandates (id, subscriber_id, channel_id, "
                        "masked_account, status, created_at, updated_at) "
                        "VALUES (:id,:sub,:channel,:masked,'active',now(),now())"
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "sub": str(subscriber_id),
                        "channel": str(mpesa_channel),
                        "masked": f"**** {str(index).zfill(4)}",
                    },
                )

            for month in range(2):
                txn_id = uuid.uuid4()
                paid_at = period_start - timedelta(days=1 + month * 30)
                await session.execute(
                    text(
                        "INSERT INTO payment_transactions (id, subscriber_id, subscription_id, "
                        "package_version_id, channel_id, amount_minor, currency, phone, status, "
                        "provider, provider_txn_id, account_reference, idempotency_key, "
                        "initiated_at, verified_at, raw_callback, created_at, updated_at) "
                        "VALUES (:id,:sub,:subscription,:version,:channel,:amount,'KES',:phone,"
                        "'succeeded','mpesa_paybill',:txn,:reference,:idempotency,:at,:at,"
                        "'{}'::jsonb,:at,:at)"
                    ),
                    {
                        "id": str(txn_id),
                        "sub": str(subscriber_id),
                        "subscription": str(subscription_id),
                        "version": str(version_id),
                        "channel": str(mpesa_channel),
                        "amount": price,
                        "phone": msisdn,
                        "txn": f"SJ{paid_at.strftime('%y%m%d')}{index:02d}{month}",
                        "idempotency": f"seed-{subscriber_id}-{month}",
                        "reference": package_name,
                        "at": paid_at,
                    },
                )

            # Two failed attempts show up in the transaction and support views.
            if index in {2, 5}:
                failed_at = NOW - timedelta(days=3 + index)
                await session.execute(
                    text(
                        "INSERT INTO payment_transactions (id, subscriber_id, subscription_id, "
                        "package_version_id, channel_id, amount_minor, currency, phone, status, "
                        "provider, provider_txn_id, account_reference, idempotency_key, "
                        "initiated_at, failure_reason, raw_callback, created_at, updated_at) "
                        "VALUES (:id,:sub,:subscription,:version,:channel,:amount,'KES',:phone,"
                        "'failed','mpesa_paybill',:txn,:reference,:idempotency,:at,"
                        "'Insufficient funds','{}'::jsonb,:at,:at)"
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "sub": str(subscriber_id),
                        "subscription": str(subscription_id),
                        "version": str(version_id),
                        "channel": str(mpesa_channel),
                        "amount": price,
                        "phone": msisdn,
                        "txn": f"SJ{datetime.now(UTC).strftime('%y%m%d')}9{index:02d}",
                        "idempotency": f"seed-{subscriber_id}-failed",
                        "reference": package_name,
                        "at": failed_at,
                    },
                )

            for session_index in range(3):
                started = NOW - timedelta(hours=2 + session_index * 9 + index)
                open_session = (
                    subscription_state not in forbidden
                    and session_index == 0
                    and index % 3 != 1
                )
                await session.execute(
                    text(
                        "INSERT INTO sessions (id, subscriber_id, subscription_id, router_id, "
                        "ip_address, started_at, ended_at, bytes_in, bytes_out, "
                        "created_at, updated_at) "
                        "VALUES (:id,:sub,:subscription,:router,:ip,:started,:ended,:bin,:bout,"
                        ":started,now())"
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "sub": str(subscriber_id),
                        "subscription": str(subscription_id),
                        "router": str(router_ids[0]),
                        "ip": f"10.0.{index}.{20 + session_index}",
                        "started": started,
                        "ended": None if open_session else started + timedelta(hours=1),
                        "bin": random.randint(20_000_000, 900_000_000),  # noqa: S311
                        "bout": random.randint(5_000_000, 200_000_000),  # noqa: S311
                    },
                )

            # Delivery history for the portal's notification screen.
            for template, channel, status in [
                ("renewal_reminder", "sms", "delivered"),
                ("expiry_notice", "email", "delivered"),
                ("grace_started", "sms", "failed"),
            ]:
                await session.execute(
                    text(
                        "INSERT INTO notification_deliveries (id, subscriber_id, channel, "
                        "template_key, recipient, subject, body, status, provider_message_id, "
                        "sent_at, created_at, updated_at) "
                        "VALUES (:id,:sub,:channel,:template,:recipient,:subject,:body,:status,"
                        ":pid,:sent,:sent,now())"
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "sub": str(subscriber_id),
                        "channel": channel,
                        "template": template,
                        "recipient": msisdn if channel == "sms" else f"user{index}@example.com",
                        "subject": template.replace("_", " ").title(),
                        "body": f"Your {template.replace('_', ' ')} from SafariNet.",
                        "status": status,
                        "pid": f"AT-{uuid.uuid4().hex[:12]}",
                        "sent": NOW - timedelta(days=index + 2),
                    },
                )

        # ── platform invoices (superadmin screens) ────────────────────────
        async with get_session_factory()() as shared:  # noqa: SIM117
            async with shared.begin():
                for number, status, period_offset, paid in [
                    ("INV-2026-11-0001", "paid", -1, True),
                    ("INV-2026-12-0002", "issued", 0, False),
                ]:
                    subtotal = 99_000
                    total = subtotal + 15_840
                    await shared.execute(
                        text(
                            "INSERT INTO public.platform_invoices (id, tenant_id, invoice_number, "
                            "period_start, period_end, subtotal_minor, tax_minor, total_minor, "
                            "amount_paid_minor, status, issued_at, due_at, paid_at, "
                            "created_at, updated_at) "
                            "VALUES (:id,:tenant,:number,:start,:end,:subtotal,:tax,:total,"
                            ":paid_amount,:status,:issued,:due,:paid_at,now(),now()) "
                            "ON CONFLICT (invoice_number) DO NOTHING"
                        ),
                        {
                            "id": str(uuid.uuid4()),
                            "tenant": str(tenant_id),
                            "number": number,
                            "start": days(30 * period_offset - 30),
                            "end": days(30 * period_offset),
                            "subtotal": subtotal,
                            "tax": 15_840,
                            "total": total,
                            "paid_amount": total if paid else 0,
                            "status": status,
                            "issued": days(30 * period_offset - 30),
                            "due": days(30 * period_offset - 25),
                            "paid_at": days(30 * period_offset - 28) if paid else None,
                        },
                    )
        print("seeded demo tenant")


async def main() -> None:
    await ensure_plans()
    try:
        tenant_id = await ensure_tenant()
    except NouError as exc:
        print(f"signup failed: {exc}")
        raise
    await seed_tenant(tenant_id)
    print(json.dumps({"tenant": TENANT_SLUG, "email": OWNER_EMAIL}, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
