"""Resolve the request's tenant and open its schema session.

The tenant is selected by, in order: an explicit ``X-Tenant-Slug`` header, the
``?tenant=`` query parameter, then the subdomain. Local verification uses the
first two because every frontend runs on ``localhost`` (Chapter 22 §22.5.1).
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from fastapi import Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nou.core.errors import ErrorCode, NouError
from nou.core.tenant_session import tenant_session


@dataclass(frozen=True, slots=True)
class TenantRef:
    id: uuid.UUID
    subdomain: str
    name: str
    status: str


@dataclass(slots=True)
class TenantContext:
    tenant: TenantRef
    session: AsyncSession


def requested_slug(request: Request) -> str | None:
    header = (request.headers.get("X-Tenant-Slug") or "").strip().lower()
    if header:
        return header
    query = (request.query_params.get("tenant") or "").strip().lower()
    if query:
        return query
    state_tenant = getattr(request.state, "tenant", None)
    subdomain = getattr(state_tenant, "subdomain", None)
    return str(subdomain).lower() if subdomain else None


async def lookup_tenant(slug: str) -> TenantRef:
    from nou.core.database import get_session_factory

    factory = get_session_factory()
    async with factory() as session:
        row = (
            await session.execute(
                text(
                    "SELECT id, subdomain, name, status FROM public.tenants "
                    "WHERE lower(subdomain) = lower(:slug) LIMIT 1"
                ),
                {"slug": slug},
            )
        ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Tenant not found.")
    if row["status"] == "archived":
        raise NouError(ErrorCode.TENANT_ARCHIVED)
    return TenantRef(
        id=uuid.UUID(str(row["id"])),
        subdomain=str(row["subdomain"]),
        name=str(row["name"]),
        status=str(row["status"]),
    )


async def require_tenant(request: Request) -> TenantRef:
    slug = requested_slug(request)
    if not slug:
        raise NouError(
            ErrorCode.VALIDATION_FAILED,
            detail="Tenant not specified. Send X-Tenant-Slug or ?tenant=.",
        )
    return await lookup_tenant(slug)


@asynccontextmanager
async def open_tenant(slug: str) -> AsyncIterator[TenantContext]:
    tenant = await lookup_tenant(slug)
    async with tenant_session(tenant.id) as session:
        yield TenantContext(tenant=tenant, session=session)


async def tenant_context(request: Request) -> AsyncIterator[TenantContext]:
    """FastAPI dependency: one transaction in the request's tenant schema."""
    slug = requested_slug(request)
    if not slug:
        raise NouError(
            ErrorCode.VALIDATION_FAILED,
            detail="Tenant not specified. Send X-Tenant-Slug or ?tenant=.",
        )
    async with open_tenant(slug) as context:
        yield context
