"""Authentication dependencies.

The middleware authenticates the session; these dependencies authorise. Role
checks are explicit and fail closed. N.O.U. staff never inherit ISP roles and
ISP staff never inherit platform roles (Chapter 22 §22.4.3).
"""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import Depends, Request

from nou.core.errors import ErrorCode, NouError
from nou.core.security.jwt import SessionClaims, TokenKind

# Role names are part of the API contract; changing them is a breaking change.
ISP_ROLES = frozenset({"isp_owner", "isp_admin", "isp_staff", "isp_readonly"})
NOU_ROLES = frozenset({"nou_support", "nou_billing", "nou_admin", "nou_superadmin"})
SUBSCRIBER_ROLES = frozenset({"subscriber"})


async def get_principal(request: Request) -> SessionClaims:
    principal = getattr(request.state, "principal", None)
    if not isinstance(principal, SessionClaims):
        raise NouError(ErrorCode.UNAUTHENTICATED)
    return principal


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
    """Placeholder for API-key scopes, resolved against the tenant schema.

    Phase 1 replaces ``request.state.api_key_scopes`` with the verified grant.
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
