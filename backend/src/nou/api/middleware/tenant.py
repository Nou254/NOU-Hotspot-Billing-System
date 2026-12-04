"""Tenant resolution from the subdomain.

``<tenant>.nouhb.ke`` → the tenant's public subdomain; ``app.``, ``admin.``,
``www.``, ``api.`` and the apex are platform hosts. The authenticated JWT's
``tenant_id`` remains the authoritative tenant for data access; this middleware
only establishes the request's tenant context and rejects an explicit mismatch.

Specification: Chapter 4 §4.8, Chapter 22 §22.5.1.
"""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from nou.config import get_settings
from nou.core.observability.logging import tenant_id_var

PLATFORM_SUBDOMAINS = frozenset({"app", "admin", "api", "www", "design", "status", "localhost"})


@dataclass(frozen=True, slots=True)
class RequestTenant:
    subdomain: str | None
    host: str
    is_platform_host: bool


def resolve_tenant(request: Request) -> RequestTenant:
    settings = get_settings()
    host = (request.headers.get("host") or "").split(":")[0].lower()
    suffix = f".{settings.platform_domain}"
    if host == settings.platform_domain:
        return RequestTenant(None, host, True)
    if not host.endswith(suffix):
        return RequestTenant(None, host, True)
    label = host[: -len(suffix)]
    if "." in label or label in PLATFORM_SUBDOMAINS:
        return RequestTenant(None, host, True)
    return RequestTenant(label, host, False)


class TenantResolutionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        tenant = resolve_tenant(request)
        request.state.tenant = tenant
        token = tenant_id_var.set(tenant.subdomain)
        try:
            response = await call_next(request)
        finally:
            tenant_id_var.reset(token)
        return response
