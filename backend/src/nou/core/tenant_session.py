"""Schema-per-tenant session factory — the isolation enforcement point.

The rule: every query that touches tenant data runs in a session whose
``search_path`` is the tenant's schema and whose role has no privileges on any
other tenant schema. Application code never sets the schema itself.

This module is the single place where ``search_path`` is written. If it is
wrong here, isolation is wrong everywhere; that is why the isolation test suite
targets this factory directly (Chapter 4 §4.10).

Specification: Chapter 4 §4.4–4.5, Chapter 21 §21.1, §21.7.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from contextvars import ContextVar, Token
from typing import Final

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from nou.config import get_settings
from nou.core.database import get_engine

_UUID_RE: Final = re.compile(r"^[0-9a-f]{32}$")
_SCHEMA_RE: Final = re.compile(r"^tenant_[0-9a-f]{32}$")

# The authenticated tenant for the current request/task. Set by middleware or
# by the worker before it calls a service.
_current_tenant_id: ContextVar[uuid.UUID | None] = ContextVar(
    "nou_current_tenant_id", default=None
)


class TenantContextError(RuntimeError):
    """Raised when tenant context is missing, malformed, or out of scope."""


def normalise_tenant_id(tenant_id: uuid.UUID | str) -> uuid.UUID:
    """Accept a UUID or its canonical string and return a UUID.

    Never accept an arbitrary schema name from a request. The schema is always
    derived from a validated UUID.
    """
    if isinstance(tenant_id, uuid.UUID):
        return tenant_id
    raw = tenant_id.strip()
    if raw.startswith("tnt_"):
        raw = raw[4:]
    try:
        return uuid.UUID(raw)
    except (ValueError, AttributeError) as exc:
        raise TenantContextError("invalid tenant identifier") from exc


def tenant_schema_name(tenant_id: uuid.UUID | str) -> str:
    """``tenant_`` + the UUID without hyphens (system requirements §2.2)."""
    value = normalise_tenant_id(tenant_id)
    schema = f"{get_settings().tenant_schema_prefix}{value.hex}"
    if not _SCHEMA_RE.match(schema):
        raise TenantContextError("refusing to build an invalid schema name")
    return schema


def schema_name_to_tenant_id(schema: str) -> uuid.UUID:
    """Inverse of :func:`tenant_schema_name`; used by the migration runner."""
    prefix = get_settings().tenant_schema_prefix
    if not schema.startswith(prefix):
        raise TenantContextError("not a tenant schema")
    raw = schema[len(prefix) :]
    if not _UUID_RE.match(raw):
        raise TenantContextError("malformed tenant schema")
    return uuid.UUID(raw)


def set_current_tenant(tenant_id: uuid.UUID | str) -> Token[uuid.UUID | None]:
    """Bind the tenant to the current context; returns the reset token."""
    return _current_tenant_id.set(normalise_tenant_id(tenant_id))


def reset_current_tenant(token: Token[uuid.UUID | None]) -> None:
    _current_tenant_id.reset(token)


def get_current_tenant() -> uuid.UUID:
    tenant_id = _current_tenant_id.get()
    if tenant_id is None:
        raise TenantContextError("no tenant context bound to this operation")
    return tenant_id


def has_tenant_context() -> bool:
    return _current_tenant_id.get() is not None


@asynccontextmanager
async def tenant_session(tenant_id: uuid.UUID | str) -> AsyncIterator[AsyncSession]:
    """Open a transaction scoped to exactly one tenant schema.

    ``SET LOCAL`` is used so the setting is reverted automatically at commit or
    rollback, even if the pooled connection is reused.
    """
    settings = get_settings()
    schema = tenant_schema_name(tenant_id)
    factory = async_sessionmaker(
        bind=get_engine(), class_=AsyncSession, expire_on_commit=False, autoflush=False
    )
    async with factory() as session:
        async with session.begin():
            # Role first: the tenant role cannot see public write paths, and it
            # has no privileges on any other tenant schema.
            await session.execute(text(f"SET LOCAL ROLE {settings.nou_tenant_role}"))
            await session.execute(
                text(f'SET LOCAL search_path TO "{schema}", public')
            )
            await session.execute(text("SET LOCAL statement_timeout = '30s'"))
            yield session


async def get_tenant_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: requires tenant middleware to have run first."""
    async with tenant_session(get_current_tenant()) as session:
        yield session


class TenantSessionFactory:
    """Explicit factory for services and workers.

    ``async with factory.session(tenant_id) as session: ...``
    """

    @asynccontextmanager
    async def session(self, tenant_id: uuid.UUID | str) -> AsyncIterator[AsyncSession]:
        async with tenant_session(tenant_id) as session:
            yield session

    @staticmethod
    def schema(tenant_id: uuid.UUID | str) -> str:
        return tenant_schema_name(tenant_id)


tenant_session_factory = TenantSessionFactory()
