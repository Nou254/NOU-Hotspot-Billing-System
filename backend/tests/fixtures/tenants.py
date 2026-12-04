"""Tenant fixtures: two isolated workspaces for the isolation suite.

The integration suite requires a real database. These builders describe the
rows it creates; the repository implementation is deliberately thin so the
fixtures stay readable.

Specification: Chapter 4 §4.10.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class TenantFixture:
    id: uuid.UUID
    slug: str
    name: str
    subdomain: str
    schema: str
    plan_id: uuid.UUID | None = None
    status: str = "active"


@dataclass(frozen=True, slots=True)
class TenantPair:
    first: TenantFixture
    second: TenantFixture
    headers: dict[str, dict[str, str]] = field(default_factory=dict)


def make_tenant(
    name: str, *, slug: str | None = None, plan_id: uuid.UUID | None = None
) -> TenantFixture:
    identifier = uuid.uuid4()
    workspace = slug or f"tenant-{identifier.hex[:8]}"
    return TenantFixture(
        id=identifier,
        slug=workspace,
        name=name,
        subdomain=workspace,
        schema=f"tenant_{workspace.replace('-', '_')}",
        plan_id=plan_id,
    )


def make_tenant_pair() -> TenantPair:
    """Two tenants with distinct schemas and request headers."""
    first = make_tenant("SafariNet ISP", slug="safarinet")
    second = make_tenant("Lakeview Networks", slug="lakeview")
    return TenantPair(
        first=first,
        second=second,
        headers={
            first.slug: {"x-tenant-slug": first.slug},
            second.slug: {"x-tenant-slug": second.slug},
        },
    )
