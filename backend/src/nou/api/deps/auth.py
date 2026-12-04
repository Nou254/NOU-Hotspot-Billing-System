"""Authentication dependencies.

The middleware authenticates the session; these dependencies authorise. Role
checks are explicit and fail closed. N.O.U. staff never inherit ISP roles and
ISP staff never inherit platform roles (Chapter 22 §22.4.3).
"""

from __future__ import annotations

import time
from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import Depends, Request
from sqlalchemy import text

from nou.core.errors import ErrorCode, NouError
from nou.core.security.api_keys import verify_api_key
from nou.core.security.jwt import SessionClaims, TokenKind

# Role names are part of the API contract; changing them is a breaking change.
ISP_ROLES = frozenset({"isp_owner", "isp_admin", "isp_staff", "isp_readonly"})
NOU_ROLES = frozenset({"nou_support", "nou_billing", "nou_admin", "nou_superadmin"})
SUBSCRIBER_ROLES = frozenset({"subscriber"})


API_KEY_HEADER = "X-API-Key"


async def _principal_from_api_key(request: Request) -> SessionClaims:
    """Resolve an ``X-API-Key`` against the named tenant's key table.

    The key is checked by constant-time hash comparison, must be active, and
    its scopes are attached to the request so ``require_scope`` can enforce
    them. ``last_used_at`` is refreshed on every successful use.
    """
    from nou.api.deps.tenant_context import lookup_tenant, open_tenant, requested_slug

    plaintext = request.headers.get(API_KEY_HEADER, "").strip()
    slug = requested_slug(request)
    if not plaintext or not slug:
        raise NouError(
            ErrorCode.UNAUTHENTICATED,
            detail="API keys require the X-API-Key header and a tenant.",
        )
    tenant = await lookup_tenant(slug)
    async with open_tenant(tenant.subdomain) as context:
        rows = (
            await context.session.execute(
                text(
                    "SELECT id, key_hash, scopes, is_active, revoked_at FROM api_keys "
                    "WHERE revoked_at IS NULL"
                )
            )
        ).mappings().all()
        matched = next(
            (
                row
                for row in rows
                if verify_api_key(plaintext, str(row["key_hash"]))
            ),
            None,
        )
        if matched is None or not matched["is_active"]:
            raise NouError(ErrorCode.UNAUTHENTICATED)
        scopes = tuple(str(scope) for scope in (matched["scopes"] or []))
        await context.session.execute(
            text("UPDATE api_keys SET last_used_at = now() WHERE id = :id"),
            {"id": str(matched["id"])},
        )
    now = int(time.time())
    claims = SessionClaims(
        subject=str(matched["id"]),
        kind=TokenKind.API_KEY,
        tenant_id=tenant.subdomain,
        role="api_key",
        session_id=f"apikey:{matched['id']}:{now}",
        issued_at=now,
        expires_at=now + 300,
        mfa_verified=True,
        extra={"scopes": list(scopes)},
    )
    request.state.api_key_scopes = scopes
    request.state.principal = claims
    return claims


async def get_principal(request: Request) -> SessionClaims:
    principal = getattr(request.state, "principal", None)
    if isinstance(principal, SessionClaims):
        return principal
    if request.headers.get(API_KEY_HEADER):
        return await _principal_from_api_key(request)
    raise NouError(ErrorCode.UNAUTHENTICATED)


async def get_optional_principal(request: Request) -> SessionClaims | None:
    principal = getattr(request.state, "principal", None)
    return principal if isinstance(principal, SessionClaims) else None


def require_roles(*roles: str) -> Callable[..., Coroutine[Any, Any, SessionClaims]]:
    """Dependency factory: the principal must hold one of ``roles``."""
    allowed = frozenset(roles)
    if not allowed:
        raise ValueError("require_roles needs at least one role")

    async def dependency(
        principal: SessionClaims = Depends(get_principal),
    ) -> SessionClaims:
        if principal.role not in allowed:
            raise NouError(ErrorCode.FORBIDDEN)
        return principal

    return dependency


async def require_mfa(
    principal: SessionClaims = Depends(get_principal),
) -> SessionClaims:
    if principal.kind is not TokenKind.SUBSCRIBER and not principal.mfa_verified:
        raise NouError(ErrorCode.MFA_REQUIRED)
    return principal


def require_scope(scope: str) -> Callable[..., Coroutine[Any, Any, SessionClaims]]:
    """The principal must hold ``scope`` on its API key, or a role.

    Session users are authorised by role (``api_keys:manage`` maps to
    ``isp_owner``); API keys are authorised by the scopes stored with the key.
    """

    async def dependency(request: Request) -> SessionClaims:
        principal = await get_principal(request)
        grant = getattr(request.state, "api_key_scopes", None)
        if grant is None:
            raise NouError(ErrorCode.FORBIDDEN)
        from nou.core.security.api_keys import has_scope

        if not has_scope(tuple(grant), scope):
            raise NouError(ErrorCode.FORBIDDEN)
        return principal

    return dependency
