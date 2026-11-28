"""Tenant dependencies.

The subdomain selects the tenant; the JWT's tenant claim must agree. The
resolved tenant UUID is the only value passed to the session factory — never a
schema name from the request.

Specification: Chapter 4 §4.5, Chapter 22 §22.5.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from contextvars import Token

from fastapi import Depends, Request
from sqlalchemy import text

from nou.core.database import get_session_factory
from nou.core.errors import ErrorCode, NouError
from nou.core.tenant_session import (
    get_current_tenant,
    reset_current_tenant,
    set_current_tenant,
)

PUBLIC_TENANT_STATUSES = frozenset({"active"})


def tenant_subdomain(request: Request) -> str:
    tenant = getattr(request.state, "tenant", None)
    subdomain = getattr(tenant, "subdomain", None)
    if not subdomain:
        raise NouError(ErrorCode.NOT_FOUND, detail="Tenant not found.")
    return str(subdomain)


async def resolve_tenant_id(subdomain: str) -> uuid.UUID:
    """Look the subdomain up in ``public.tenants``.

    Retrieval is deliberately narrow: id and status only. The tenant role
    cannot read this table; this query runs as the platform role.
    """
    factory = get_session_factory()
    async with factory() as session:
        result = await session.execute(
            text(
                "SELECT id, status FROM public.tenants "
                "WHERE subdomain = :subdomain LIMIT 1"
            ),
            {"subdomain": subdomain},
        )
        row = result.first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Tenant not found.")
    tenant_id, status = row
    if status == "archived":
        raise NouError(ErrorCode.TENANT_ARCHIVED)
    if status == "pending_verification":
        raise NouError(ErrorCode.TENANT_PENDING)
    return uuid.UUID(str(tenant_id))


async def get_tenant_id(request: Request) -> AsyncIterator[uuid.UUID]:
    """Bind the tenant context for the request and expose the UUID."""
    tenant_id = await resolve_tenant_id(tenant_subdomain(request))
    token: Token[uuid.UUID | None] = set_current_tenant(tenant_id)
    try:
        yield tenant_id
    finally:
        reset_current_tenant(token)


def current_tenant_id() -> uuid.UUID:
    """For services that run below the dependency layer."""
    return get_current_tenant()


TenantId = get_tenant_id
