"""Seed the two demo tenants used by local verification and the screenshots.

Everything is deterministic: identifiers are UUID v5 derived from the demo
slug, so a screenshot taken today matches one taken tomorrow and the visual
regression baseline is stable.

Demo accounts (Chapter 26 §26.2)::

    ISP owner       admin@safarinet.co.ke   Demo1234!
    ISP staff       ops@safarinet.co.ke     Demo1234!
    N.O.U. staff    admin@nouhb.ke          Demo1234!

Usage::

    python backend/scripts/seed_dev_data.py           # idempotent
    python backend/scripts/seed_dev_data.py --reset   # drop and rebuild schemas
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import uuid
from datetime import timedelta
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = BACKEND_ROOT / "src"
for path in (str(SRC_ROOT), str(BACKEND_ROOT), str(BACKEND_ROOT / "scripts")):
    if path not in sys.path:
        sys.path.insert(0, path)

from sqlalchemy import text  # noqa: E402
from sqlalchemy.dialects.postgresql import insert as pg_insert  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from nou.config import get_settings  # noqa: E402
from nou.core.security.passwords import hash_password  # noqa: E402
from nou.core.tenant_session import tenant_schema_name  # noqa: E402
from nou.models import TENANT_TABLES, Base  # noqa: E402
from nou.utils.time import add_months, utc_now  # noqa: E402

DEMO_PASSWORD = "Demo1234!"

NAMESPACE = uuid.UUID("6f1c6a2e-1b40-5d0a-9a3e-2d6b4c8e7f10")


def demo_id(*parts: str) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, ":".join(parts))


async def ensure_schema(connection: AsyncConnection, schema: str, *, drop: bool = False) -> None:
    quote = f'"{schema}"'
    if drop:
        await connection.execute(text(f"DROP SCHEMA IF EXISTS {quote} CASCADE"))
    await connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {quote}"))
    for statement in (
        f"GRANT USAGE ON SCHEMA {quote} TO nou_app_tenant",
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {quote} TO nou_app_tenant",
        f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA {quote} TO nou_app_tenant",
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA {quote} "
        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO nou_app_tenant",
    ):
        await connection.execute(text(statement))


async def upsert(
    connection: AsyncConnection, key: str, rows: list[dict[str, Any]], conflict: list[str]
) -> None:
    table = Base.metadata.tables[key]
    statement = pg_insert(table).values(rows)
    update = {
        column.name: statement.excluded[column.name]
        for column in table.columns
        if column.name not in conflict and column.name != "created_at"
    }
    await connection.execute(
        statement.on_conflict_do_update(index_elements=conflict, set_=update)
    )


async def insert(connection: AsyncConnection, key: str, rows: list[dict[str, Any]]) -> None:
    if rows:
        await connection.execute(Base.metadata.tables[key].insert(), rows)


# ---------------------------------------------------------------------------
# Shared data
# ---------------------------------------------------------------------------


async def seed_shared(connection: AsyncConnection) -> None:
    now = utc_now()
    plans = [
        {
            "id": demo_id("plan", "starter"),
            "code": "starter",
            "name": "Starter",
            "monthly_fee_minor": 500_000,
            "per_subscriber_fee_minor": 2_000,
            "included_subscribers": 100,
            "max_subscribers": 500,
            "features": {"api_access": False, "white_label": False},
        },
        {
            "id": demo_id("plan", "growth"),
            "code": "growth",
            "name": "Growth",
            "monthly_fee_minor": 1_500_000,
            "per_subscriber_fee_minor": 1_500,
            "included_subscribers": 500,
            "max_subscribers": 5_000,
            "features": {"api_access": True, "white_label": True},
        },
        {
            "id": demo_id("plan", "scale"),
            "code": "scale",
            "name": "Scale",
            "monthly_fee_minor": 3_500_000,
            "per_subscriber_fee_minor": 1_000,
            "included_subscribers": 2_000,
            "max_subscribers": 100_000,
            "features": {"api_access": True, "white_label": True, "priority_support": True},
        },
    ]
    await upsert(connection, "plans", plans, ["code"])

    await upsert(
        connection,
        "nou_staff",
        [
            {
                "id": demo_id("nou-staff", "admin"),
                "email": "admin@nouhb.ke",
                "name": "N.O.U. Platform Admin",
                "role": "nou_superadmin",
                "password_hash": hash_password(DEMO_PASSWORD),
                "mfa_enrolled": False,
                "is_active": True,
            },
            {
                "id": demo_id("nou-staff", "support"),
                "email": "support@nouhb.ke",
                "name": "N.O.U. Support",
                "role": "nou_support",
                "password_hash": hash_password(DEMO_PASSWORD),
                "mfa_enrolled": False,
                "is_active": True,
            },
        ],
        ["email"],
    )

    templates = [
        ("payment_success", "sms", "Payment received",
         "Hi {{ name }}, we received KES {{ amount }} for {{ package }}. "
         "Your internet is active until {{ period_end }}. SafariNet."),
        ("subscription_expiring", "sms", "Your plan expires soon",
         "Hi {{ name }}, your {{ package }} plan ends on {{ period_end }}. "
         "Renew today to stay connected. SafariNet."),
        ("subscription_expired", "sms", "You are in grace",
         "Hi {{ name }}, your plan ended on {{ period_end }}. You have until "
         "{{ grace_ends_at }} before your connection is suspended."),
        ("payment_failed", "sms", "Payment did not go through",
         "Hi {{ name }}, your payment of KES {{ amount }} was not completed. "
         "Dial *334# or tap the link to try again."),
        ("welcome", "sms", "Welcome to SafariNet",
         "Karibu {{ name }}! Your account is ready. Connect to SafariNet-WiFi "
         "and enter your number to get online."),
        ("invoice_issued", "email", "Your N.O.U. invoice {{ invoice_number }}",
         "Hi {{ name }}, invoice {{ invoice_number }} for {{ period }} is ready. "
         "Total KES {{ total }}. Due {{ due_at }}."),
    ]
    await upsert(
        connection,
        "notification_templates",
        [
            {
                "id": demo_id("template", key, channel),
                "key": key,
                "channel": channel,
                "version": 1,
                "subject": subject,
                "body": body,
                "locale": "en-KE",
            }
            for key, channel, subject, body in templates
        ],
        ["key", "channel", "version"],
    )

    await upsert(
        connection,
        "global_settings",
        [
            {
                "id": demo_id("global-setting", "enforcement"),
                "key": "enforcement",
                "value": {"block_day": 31, "suspend_day": 60, "grace_hours": 72},
                "description": "Platform-wide enforcement policy",
                "updated_by": "seed",
            },
            {
                "id": demo_id("global-setting", "branding"),
                "key": "branding",
                "value": {"product": "N.O.U. Hotspot Biller", "support_email": "support@nouhb.ke"},
                "description": "Platform identity",
                "updated_by": "seed",
            },
        ],
        ["key"],
    )

    await upsert(
        connection,
        "feature_flags",
        [
            {
                "id": demo_id("flag", "public_api"),
                "key": "public_api",
                "description": "ISP public API and webhooks",
                "enabled_globally": True,
                "enabled_tenant_ids": [],
                "rollout_percent": 100,
            },
            {
                "id": demo_id("flag", "auto_renewal"),
                "key": "auto_renewal",
                "description": "Subscriber auto-renewal mandates",
                "enabled_globally": False,
                "enabled_tenant_ids": [str(demo_id("tenant", "safarinet"))],
                "rollout_percent": 0,
            },
        ],
        ["key"],
    )

# ---------------------------------------------------------------------------
# Shared billing history
# ---------------------------------------------------------------------------


async def seed_billing(connection: AsyncConnection) -> None:
    """Platform invoices, payments and snapshots.

    These rows reference ``tenants``, so this runs after the tenant rows exist.
    """

    now = utc_now()
    # A closed month so the superadmin revenue screens and the reconciliation
    # screens have history to render.
    period_start = (now - timedelta(days=60)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    tenant_id = demo_id("tenant", "safarinet")
    invoice_id = demo_id("platform-invoice", "safarinet", period_start.date().isoformat())
    await upsert(
        connection,
        "billing_periods",
        [
            {
                "id": demo_id("billing-period", period_start.date().isoformat()),
                "tenant_id": tenant_id,
                "period_start": period_start,
                "period_end": add_months(period_start, 1),
                "status": "closed",
                "closed_at": add_months(period_start, 1) + timedelta(days=2),
                "closed_by": "seed",
                "totals": {"gross_minor": 12_400_000, "fees_minor": 248_000},
            }
        ],
        ["tenant_id", "period_start"],
    )
    await upsert(
        connection,
        "platform_invoices",
        [
            {
                "id": invoice_id,
                "tenant_id": tenant_id,
                "invoice_number": f"NOU-{period_start:%Y%m}-0001",
                "period_start": period_start,
                "period_end": add_months(period_start, 1),
                "subtotal_minor": 1_500_000,
                "tax_minor": 240_000,
                "total_minor": 1_740_000,
                "amount_paid_minor": 1_740_000,
                "status": "paid",
                "issued_at": add_months(period_start, 1),
                "due_at": add_months(period_start, 1) + timedelta(days=14),
                "paid_at": add_months(period_start, 1) + timedelta(days=6),
            }
        ],
        ["invoice_number"],
    )
    await upsert(
        connection,
        "platform_invoice_payments",
        [
            {
                "id": demo_id("platform-payment", "safarinet", period_start.date().isoformat()),
                "invoice_id": invoice_id,
                "amount_minor": 1_740_000,
                "method": "bank_transfer",
                "reference": f"KCB-{period_start:%Y%m}-7781",
                "received_at": add_months(period_start, 1) + timedelta(days=6),
            }
        ],
        ["invoice_id", "reference"],
    )
    await upsert(
        connection,
        "snapshots",
        [
            {
                "id": demo_id("snapshot", "safarinet", period_start.date().isoformat()),
                "tenant_id": tenant_id,
                "kind": "monthly",
                "period_start": period_start,
                "period_end": add_months(period_start, 1),
                "metrics": {
                    "mrr_minor": 1_450_000,
                    "active_subscribers": 5,
                    "churned_subscribers": 1,
                    "arpu_minor": 290_000,
                },
            }
        ],
        ["tenant_id", "period_start", "kind"],
    )


# ---------------------------------------------------------------------------
# Tenants
# ---------------------------------------------------------------------------

TENANT_SPECS = (
    {
        "slug": "safarinet",
        "name": "SafariNet ISP",
        "legal_name": "SafariNet Networks Limited",
        "email": "admin@safarinet.co.ke",
        "phone": "+254712345000",
        "plan": demo_id("plan", "growth"),
        "owner": "Amina Wanjiru",
        "primary": "#087EAD",
        "full": True,
    },
    {
        "slug": "mwangaza",
        "name": "Mwangaza Fibre",
        "legal_name": "Mwangaza Fibre Kenya Limited",
        "email": "admin@mwangaza.co.ke",
        "phone": "+254798765000",
        "plan": demo_id("plan", "starter"),
        "owner": "Daniel Kiptoo",
        "primary": "#0F766E",
        "full": False,
    },
)


async def seed_tenant(connection: AsyncConnection, spec: dict[str, Any]) -> None:
    slug = spec["slug"]
    now = utc_now()
    password = hash_password(DEMO_PASSWORD)

    await connection.execute(
        text("SELECT set_config('search_path', :path, true)"),
        {"path": f"{tenant_schema_name(demo_id('tenant', slug))}, public"},
    )

    owner_id = demo_id(slug, "user", "owner")
    users = [
        {
            "id": owner_id,
            "email": spec["email"],
            "name": spec["owner"],
            "role": "isp_owner",
            "password_hash": password,
            "mfa_enrolled": False,
            "is_active": True,
        }
    ]
    if spec["full"]:
        users += [
            {
                "id": demo_id(slug, "user", "ops"),
                "email": "ops@safarinet.co.ke",
                "name": "Brian Otieno",
                "role": "isp_admin",
                "password_hash": password,
                "mfa_enrolled": False,
                "is_active": True,
            },
            {
                "id": demo_id(slug, "user", "readonly"),
                "email": "readonly@safarinet.co.ke",
                "name": "Cynthia Mwangi",
                "role": "isp_readonly",
                "password_hash": password,
                "mfa_enrolled": False,
                "is_active": True,
            },
        ]
    await insert(connection, "users", users)

    await insert(
        connection,
        "tenant_settings",
        [
            {"id": demo_id(slug, "setting", key), "key": key, "value": value, "updated_by": "seed"}
            for key, value in {
                "business": {
                    "display_name": spec["name"],
                    "support_phone": spec["phone"],
                    "support_email": spec["email"],
                    "primary_color": spec["primary"],
                },
                "billing": {"grace_hours": 72, "currency": "KES", "timezone": "Africa/Nairobi"},
                "portal": {"headline": f"Welcome to {spec['name']}", "show_speed": True},
                "notifications": {"sms_sender": "NOU", "reminder_days_before": [3, 1]},
            }.items()
        ],
    )

    cbd = demo_id(slug, "zone", "cbd")
    westlands = demo_id(slug, "zone", "westlands")
    await insert(
        connection,
        "zones",
        [
            {"id": cbd, "name": "Nairobi CBD", "description": "Downtown coverage", "is_active": True},
            {"id": westlands, "name": "Westlands", "description": "Westlands and Parklands", "is_active": True},
        ],
    )

    site_cbd = demo_id(slug, "site", "kenyatta-avenue")
    site_wst = demo_id(slug, "site", "westlands-square")
    await insert(
        connection,
        "sites",
        [
            {"id": site_cbd, "zone_id": cbd, "name": "Kenyatta Avenue", "address": "Kenyatta Ave, Nairobi",
             "latitude": -1.2841, "longitude": 36.8233, "is_active": True},
            {"id": site_wst, "zone_id": westlands, "name": "Westlands Square",
             "address": "Ring Road Westlands", "latitude": -1.2650, "longitude": 36.8020, "is_active": True},
        ],
    )

    router_cbd = demo_id(slug, "router", "cbd-core-01")
    router_wst = demo_id(slug, "router", "wst-edge-01")
    await insert(
        connection,
        "routers",
        [
            {"id": router_cbd, "site_id": site_cbd, "name": "CBD-CORE-01", "serial_number": f"{slug.upper()}-RB5009-0001",
             "model": "MikroTik RB5009", "mac_address": "48:8F:5A:00:00:01", "status": "online",
             "firmware_version": "7.16.1", "agent_version": "1.0.0", "tunnel_ip": "10.66.0.11",
             "last_seen_at": now, "enrolled_at": now - timedelta(days=45)},
            {"id": router_wst, "site_id": site_wst, "name": "WST-EDGE-01", "serial_number": f"{slug.upper()}-HAPAX3-0002",
             "model": "MikroTik hAP ax3", "mac_address": "48:8F:5A:00:00:02", "status": "offline",
             "firmware_version": "7.16.1", "agent_version": "1.0.0", "tunnel_ip": "10.66.0.12",
             "last_seen_at": now - timedelta(hours=6), "enrolled_at": now - timedelta(days=20)},
        ],
    )

    packages = [
        ("home-basic", "Home Basic 5 Mbps", 250_000, 5_000, 2_000, 2, cbd),
        ("home-plus", "Home Plus 10 Mbps", 350_000, 10_000, 5_000, 4, cbd),
        ("business", "Business 20 Mbps", 550_000, 20_000, 10_000, 8, westlands),
    ]
    if not spec["full"]:
        packages = packages[:1]

    package_rows = []
    version_rows = []
    versions: dict[str, uuid.UUID] = {}
    for code, name, price, down, up, devices, _zone in packages:
        package_id = demo_id(slug, "package", code)
        version_id = demo_id(slug, "package-version", code, "1")
        versions[code] = version_id
        package_rows.append({
            "id": package_id, "code": code, "name": name,
            "description": f"{name} — monthly, {devices} device{'s' if devices > 1 else ''}",
            "price_minor": price, "billing_period_months": 1, "data_cap_mb": None,
            "speed_down_kbps": down, "speed_up_kbps": up, "device_limit": devices,
            "grace_hours": 72, "is_active": True, "current_version_id": version_id,
        })
        version_rows.append({
            "id": version_id, "package_id": package_id, "version": 1, "name": name,
            "price_minor": price, "billing_period_months": 1, "data_cap_mb": None,
            "speed_down_kbps": down, "speed_up_kbps": up, "device_limit": devices,
            "grace_hours": 72, "effective_from": now - timedelta(days=60), "locked_at": None,
        })
    await insert(connection, "packages", package_rows)
    await insert(connection, "package_versions", version_rows)

    channel_paybill = demo_id(slug, "channel", "paybill")
    channels = [
        {"id": channel_paybill, "kind": "mpesa_paybill", "display_name": "M-Pesa Paybill",
         "shortcode": "247247", "account_prefix": spec["slug"].upper(), "credentials_enc": None,
         "status": "verified", "verified_at": now - timedelta(days=40), "verified_by": "seed",
         "is_default": True},
        {"id": demo_id(slug, "channel", "till"), "kind": "mpesa_till", "display_name": "M-Pesa Buy Goods",
         "shortcode": "5566778", "account_prefix": None, "credentials_enc": None,
         "status": "unverified", "verified_at": None, "verified_by": None, "is_default": False},
        {"id": demo_id(slug, "channel", "cash"), "kind": "cash", "display_name": "Cash at office",
         "shortcode": None, "account_prefix": None, "credentials_enc": None,
         "status": "verified", "verified_at": now - timedelta(days=40), "verified_by": "seed",
         "is_default": False},
    ]
    await insert(connection, "payment_channels", channels)

    if spec["full"]:
        await seed_subscribers(connection, slug, versions, channel_paybill, router_cbd, now)


async def seed_subscribers(
    connection: AsyncConnection,
    slug: str,
    versions: dict[str, uuid.UUID],
    channel_id: uuid.UUID,
    router_id: uuid.UUID,
    now: Any,
) -> None:
    people = [
        ("Grace Njeri", "+254712345001", "active", "home-plus", 12),
        ("Peter Kamau", "+254712345002", "grace", "home-basic", -2),
        ("Mary Achieng", "+254712345003", "suspended", "home-plus", -10),
        ("John Mwangi", "+254712345004", "pending_payment", "home-basic", 0),
        ("Esther Wambui", "+254712345005", "ended", "business", -45),
    ]
    subscribers = []
    subscriptions = []
    payments = []
    commands = []
    transitions = []

    for index, (name, msisdn, state, package_code, day_offset) in enumerate(people, start=1):
        subscriber_id = demo_id(slug, "subscriber", msisdn)
        subscription_id = demo_id(slug, "subscription", msisdn)
        period_start = now - timedelta(days=30) if day_offset <= 0 else now - timedelta(days=18)
        period_end = period_start + timedelta(days=30)
        grace_end = period_end + timedelta(hours=72) if state in {"grace", "suspended"} else None

        subscribers.append({
            "id": subscriber_id,
            "msisdn": msisdn,
            "name": name,
            "email": f"{name.split()[0].lower()}.{name.split()[1].lower()}@example.co.ke",
            "status": "terminated" if state == "ended" else ("pending" if state == "pending_payment" else "active"),
            "zone_id": demo_id(slug, "zone", "cbd"),
            "notes": None,
            "marketing_opt_in": True,
            "last_seen_at": now - timedelta(hours=index),
        })
        subscriptions.append({
            "id": subscription_id,
            "subscriber_id": subscriber_id,
            "package_version_id": versions[package_code],
            "router_id": router_id,
            "state": state,
            "current_period_start": period_start if state != "pending_payment" else None,
            "current_period_end": period_end if state != "pending_payment" else None,
            "grace_ends_at": grace_end if state == "grace" else None,
            "suspended_at": period_end + timedelta(days=3) if state == "suspended" else None,
            "ended_at": now + timedelta(days=day_offset) if state == "ended" else None,
            "ended_reason": "subscription_lapsed" if state == "ended" else None,
            "auto_renew": state == "active",
            "next_reminder_at": period_end - timedelta(days=3) if state == "active" else None,
            "renewal_count": 2 if state in {"active", "grace"} else 0,
        })
        if state != "pending_payment":
            payments.append({
                "id": demo_id(slug, "payment", msisdn, "1"),
                "subscriber_id": subscriber_id,
                "subscription_id": subscription_id,
                "package_version_id": versions[package_code],
                "channel_id": channel_id,
                "amount_minor": 350_000 if package_code == "home-plus" else (250_000 if package_code == "home-basic" else 550_000),
                "currency": "KES",
                "phone": msisdn,
                "status": "succeeded",
                "provider": "mock",
                "provider_txn_id": f"MOCK-{index:04d}DEMO",
                "account_reference": f"{slug.upper()}{msisdn[-6:]}",
                "idempotency_key": f"seed-{slug}-{index}",
                "initiated_at": period_start,
                "verified_at": period_start + timedelta(seconds=42),
                "failure_reason": None,
                "raw_callback": {"seed": True},
            })
        else:
            payments.append({
                "id": demo_id(slug, "payment", msisdn, "pending"),
                "subscriber_id": subscriber_id,
                "subscription_id": subscription_id,
                "package_version_id": versions[package_code],
                "channel_id": channel_id,
                "amount_minor": 250_000,
                "currency": "KES",
                "phone": msisdn,
                "status": "pending",
                "provider": "mock",
                "provider_txn_id": f"MOCK-{index:04d}PEND",
                "account_reference": f"{slug.upper()}{msisdn[-6:]}",
                "idempotency_key": f"seed-{slug}-{index}-pending",
                "initiated_at": now - timedelta(minutes=4),
                "verified_at": None,
                "failure_reason": None,
                "raw_callback": {},
            })
        if state in {"active", "grace", "suspended"}:
            commands.append({
                "id": demo_id(slug, "command", msisdn, "activate"),
                "subscription_id": subscription_id,
                "router_id": router_id,
                "command_type": "activate" if state != "suspended" else "suspend",
                "payload": {"msisdn": msisdn, "package_version_id": str(versions[package_code])},
                "status": "applied",
                "attempts": 1,
                "max_attempts": 5,
                "idempotency_key": f"seed-{slug}-{msisdn}-activate",
                "dispatched_at": period_start + timedelta(seconds=5),
                "applied_at": period_start + timedelta(seconds=8),
                "expires_at": period_start + timedelta(hours=1),
                "last_error": None,
            })
        transitions.append({
            "id": demo_id(slug, "transition", msisdn, state),
            "entity_id": subscription_id,
            "entity_type": "subscription",
            "tenant_id": demo_id("tenant", slug),
            "from_state": "pending_payment" if state != "pending_payment" else None,
            "to_state": state,
            "guard_results": {"payment_verified": True, "router_acknowledged": True},
            "triggered_by": "webhook",
            "triggered_by_id": None,
            "reason": "seed",
            "occurred_at": period_start + timedelta(seconds=45),
        })

    await insert(connection, "subscribers", subscribers)
    await insert(connection, "subscriptions", subscriptions)
    await insert(connection, "payment_transactions", payments)
    await insert(connection, "provisioning_commands", commands)
    await insert(connection, "state_transitions", transitions)

    await insert(
        connection,
        "notification_deliveries",
        [
            {
                "id": demo_id(slug, "delivery", "peter-reminder"),
                "subscriber_id": demo_id(slug, "subscriber", "+254712345002"),
                "channel": "sms",
                "template_key": "subscription_expiring",
                "recipient": "+254712345002",
                "subject": None,
                "body": "Hi Peter, your Home Basic plan ends in 3 days. Renew to stay connected.",
                "status": "delivered",
                "provider_message_id": "mock-1001",
                "sent_at": now - timedelta(days=3),
                "error": None,
            }
        ],
    )


async def seed_all(*, reset: bool) -> None:
    settings = get_settings()
    engine = create_async_engine(settings.async_database_url, poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await seed_shared(connection)

            # Tenants first: the platform billing history references them.
            for spec in TENANT_SPECS:
                tenant_id = demo_id("tenant", spec["slug"])
                await upsert(
                    connection,
                    "tenants",
                    [
                        {
                            "id": tenant_id,
                            "subdomain": spec["slug"],
                            "name": spec["name"],
                            "legal_name": spec["legal_name"],
                            "contact_email": spec["email"],
                            "contact_phone": spec["phone"],
                            "status": "active",
                            "plan_id": spec["plan"],
                            "schema_name": tenant_schema_name(tenant_id),
                            "branding": {"primary": spec["primary"], "logo_text": spec["name"]},
                            "settings": {"timezone": "Africa/Nairobi", "currency": "KES"},
                            "owner_user_id": demo_id(spec["slug"], "user", "owner"),
                        }
                    ],
                    ["subdomain"],
                )

        async with engine.begin() as connection:
            await seed_billing(connection)

        for spec in TENANT_SPECS:
            tenant_id = demo_id("tenant", spec["slug"])
            schema = tenant_schema_name(tenant_id)
            async with engine.begin() as connection:
                await ensure_schema(connection, schema, drop=reset)

            from migrate_tenants import migrate_schema

            await asyncio.to_thread(migrate_schema, schema)

            async with engine.begin() as connection:
                await ensure_schema(connection, schema)
                await connection.execute(text(f'SET search_path TO "{schema}", public'))
                await connection.execute(
                    text(
                        "TRUNCATE " + ", ".join(TENANT_TABLES) + " RESTART IDENTITY CASCADE"
                    )
                )
                await seed_tenant(connection, spec)
            print(f"  seeded {spec['name']} ({schema})")
    finally:
        await engine.dispose()


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", help="drop tenant schemas first")
    args = parser.parse_args()
    print("seeding demo data ...")
    await seed_all(reset=args.reset)
    print("done")
    print("  ISP owner     admin@safarinet.co.ke / Demo1234!")
    print("  ISP staff     ops@safarinet.co.ke   / Demo1234!")
    print("  N.O.U. staff  admin@nouhb.ke        / Demo1234!")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
