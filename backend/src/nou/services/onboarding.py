"""Tenant onboarding: signup → schema → migrations → owner → defaults.

Signup is the only operation that creates a schema. It runs the tenant
migration set before returning, so a tenant is never visible with a half-built
schema (Chapter 4 §4.1, Chapter 7 §7.3).
"""

from __future__ import annotations

import asyncio
import os
import re
import uuid
from pathlib import Path
from typing import Any

from sqlalchemy import text

from nou.config import get_settings
from nou.core.database import get_session_factory
from nou.core.errors import ErrorCode, NouError
from nou.core.security.passwords import hash_password
from nou.core.tenant_session import tenant_schema_name
from nou.utils.phone import normalise_phone
from nou.utils.time import utc_now

BACKEND_ROOT = Path(__file__).resolve().parents[3]
_SLUG = re.compile(r"^[a-z][a-z0-9-]{2,30}$")
RESERVED = {"app", "admin", "api", "www", "design", "status", "mail", "support", "billing"}


def _run_tenant_migrations(schema: str) -> None:
    from alembic import command
    from alembic.config import Config

    os.environ["TENANT_SCHEMA"] = schema
    try:
        config = Config(str(BACKEND_ROOT / "alembic.ini"))
        config.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
        config.set_main_option("sqlalchemy.url", get_settings().async_database_url)
        command.upgrade(config, "head")
    finally:
        os.environ.pop("TENANT_SCHEMA", None)


async def signup_tenant(
    *,
    organisation: str,
    subdomain: str,
    email: str,
    phone: str,
    owner_name: str,
    password: str,
    plan_code: str = "starter",
) -> dict[str, Any]:
    slug = subdomain.strip().lower()
    if not _SLUG.match(slug) or slug in RESERVED:
        raise NouError(
            ErrorCode.VALIDATION_FAILED,
            detail="Subdomain must be 3–31 lowercase letters, digits or hyphens.",
        )
    msisdn = normalise_phone(phone)

    tenant_id = uuid.uuid4()
    schema = tenant_schema_name(tenant_id)
    factory = get_session_factory()

    async with factory() as session:
        async with session.begin():
            exists = (
                await session.execute(
                    text("SELECT 1 FROM public.tenants WHERE lower(subdomain)=lower(:slug)"),
                    {"slug": slug},
                )
            ).scalar_one_or_none()
            if exists:
                raise NouError(ErrorCode.ALREADY_EXISTS, detail="That subdomain is taken.")
            plan = (
                await session.execute(
                    text("SELECT id FROM public.plans WHERE code = :code"), {"code": plan_code}
                )
            ).scalar_one_or_none()
            await session.execute(
                text(
                    """
                    INSERT INTO public.tenants
                      (id, subdomain, name, legal_name, contact_email, contact_phone,
                       status, plan_id, schema_name, branding, settings, created_at, updated_at)
                    VALUES
                      (:id, :subdomain, :name, :name, :email, :phone, 'active', :plan_id,
                       :schema, CAST(:branding AS jsonb), '{}'::jsonb, now(), now())
                    """
                ),
                {
                    "id": str(tenant_id),
                    "subdomain": slug,
                    "name": organisation.strip(),
                    "email": email.strip().lower(),
                    "phone": msisdn,
                    "plan_id": str(plan) if plan else None,
                    "schema": schema,
                    "branding": '{"primary": "#087EAD"}',
                },
            )
            await session.execute(
                text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
            )
            await session.execute(
                text(f'GRANT USAGE ON SCHEMA "{schema}" TO nou_app_tenant')
            )

    try:
        await asyncio.to_thread(_run_tenant_migrations, schema)
    except Exception as exc:
        # Roll the tenant row back so the subdomain is free to retry.
        async with factory() as session:
            async with session.begin():
                await session.execute(
                    text("DELETE FROM public.tenants WHERE id = :id"), {"id": str(tenant_id)}
                )
                await session.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        raise NouError(
            ErrorCode.SERVICE_UNAVAILABLE, detail="Tenant provisioning failed; try again."
        ) from exc

    owner_id = uuid.uuid4()
    try:
        await _create_owner(
            factory,
            tenant_id=tenant_id,
            schema=schema,
            owner_id=owner_id,
            email=email,
            owner_name=owner_name,
            password=password,
            organisation=organisation,
            msisdn=msisdn,
        )
    except Exception as exc:
        # A tenant without an owner is unusable and would hold the subdomain
        # hostage, so the whole provisioning is rolled back here too.
        async with factory() as session:
            async with session.begin():
                await session.execute(
                    text("DELETE FROM public.tenants WHERE id = :id"), {"id": str(tenant_id)}
                )
                await session.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        raise NouError(
            ErrorCode.SERVICE_UNAVAILABLE, detail="Tenant provisioning failed; try again."
        ) from exc

    created_at = utc_now()
    return {
        "tenant_id": str(tenant_id),
        "subdomain": slug,
        "schema": schema,
        "owner_id": str(owner_id),
        "status": "active",
        "created_at": created_at.isoformat(),
    }


async def _create_owner(
    factory: Any,
    *,
    tenant_id: uuid.UUID,
    schema: str,
    owner_id: uuid.UUID,
    email: str,
    owner_name: str,
    password: str,
    organisation: str,
    msisdn: str,
) -> None:
    async with factory() as session:
        async with session.begin():
            await session.execute(text(f'SET LOCAL search_path TO "{schema}", public'))
            for statement in (
                f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA "{schema}" '
                "TO nou_app_tenant",
                f'ALTER DEFAULT PRIVILEGES IN SCHEMA "{schema}" '
                "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO nou_app_tenant",
            ):
                await session.execute(text(statement))
            await session.execute(
                text(
                    """
                    INSERT INTO users (id, email, name, role, password_hash, mfa_enrolled,
                                       is_active, created_at, updated_at)
                    VALUES (:id, :email, :name, 'isp_owner', :hash, false, true, now(), now())
                    """
                ),
                {
                    "id": str(owner_id),
                    "email": email.strip().lower(),
                    "name": owner_name,
                    "hash": hash_password(password),
                },
            )
            await session.execute(
                text(
                    "INSERT INTO tenant_settings (id, key, value, updated_by, created_at, updated_at) "
                    "VALUES (:id, 'business', CAST(:value AS jsonb), 'signup', now(), now())"
                ),
                {
                    "id": str(uuid.uuid4()),
                    "value": (
                        '{"display_name": %s, "support_email": %s, "support_phone": %s, '
                        '"primary_color": "#087EAD"}'
                    )
                    % (_json(organisation), _json(email), _json(msisdn)),
                },
            )
            for key, value in (
                ("billing", '{"grace_hours": 72, "currency": "KES", "timezone": "Africa/Nairobi"}'),
                ("portal", '{"headline": "Connect in seconds"}'),
            ):
                await session.execute(
                    text(
                        "INSERT INTO tenant_settings (id, key, value, updated_by, created_at, updated_at) "
                        "VALUES (:id, :key, CAST(:value AS jsonb), 'signup', now(), now())"
                    ),
                    {"id": str(uuid.uuid4()), "key": key, "value": value},
                )
            await session.execute(
                text("UPDATE public.tenants SET owner_user_id = :owner WHERE id = :id"),
                {"owner": str(owner_id), "id": str(tenant_id)},
            )


def _json(value: str) -> str:
    import json

    return json.dumps(value)


async def enroll_router(
    *, tenant_id: uuid.UUID, name: str, serial_number: str, site_id: uuid.UUID | None = None
) -> dict[str, Any]:
    """Register a router and issue its one-time enrollment token."""
    import hashlib
    import secrets
    from datetime import timedelta

    from nou.core.tenant_session import tenant_session

    token = secrets.token_urlsafe(32)
    router_id = uuid.uuid4()
    async with tenant_session(tenant_id) as session:
        async with session.begin():
            await session.execute(
                text(
                    "INSERT INTO routers (id, site_id, name, serial_number, status, "
                    "created_at, updated_at) VALUES (:id, :site_id, :name, :serial, 'pending', now(), now())"
                ),
                {
                    "id": str(router_id),
                    "site_id": str(site_id) if site_id else None,
                    "name": name,
                    "serial": serial_number,
                },
            )
    async with get_session_factory()() as session:
        async with session.begin():
            await session.execute(
                text(
                    "INSERT INTO public.enrollment_tokens "
                    "(id, tenant_id, router_serial, token_hash, expires_at, issued_by, created_at, updated_at) "
                    "VALUES (:id, :tenant_id, :serial, :hash, :expires, 'onboarding', now(), now())"
                ),
                {
                    "id": str(uuid.uuid4()),
                    "tenant_id": str(tenant_id),
                    "serial": serial_number,
                    "hash": hashlib.sha256(token.encode()).hexdigest(),
                    "expires": utc_now() + timedelta(hours=24),
                },
            )
    return {
        "router_id": str(router_id),
        "enrollment_token": token,
        "expires_in_hours": 24,
        "agent_config": {"endpoint": get_settings().wireguard_endpoint},
    }
