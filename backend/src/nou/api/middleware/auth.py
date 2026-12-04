"""Session authentication middleware.

Validates the access JWT (cookie or ``Authorization: Bearer``), rejects
revoked/expired sessions, and attaches the principal to the request. API-key
authentication is resolved by the dependency layer, because it requires a
tenant-schema lookup.

The public endpoint set is explicit and small (Chapter 22 §22.14.1). Every
other path requires a credential.

Specification: Chapter 22 §22.4, Chapter 23 §23.5.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable

from redis.exceptions import RedisError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from nou.api.cookies import SESSION_COOKIE_NAME
from nou.core.errors import ErrorCode, NouError, problem_response
from nou.core.redis import REVOCATION_PREFIX, get_redis
from nou.core.security.jwt import TokenError, decode_token

logger = logging.getLogger(__name__)

# Exact paths served without a credential. A bare "/" cannot live in the
# prefix list: every path starts with it and nothing would be protected.
PUBLIC_EXACT_PATHS: tuple[str, ...] = (
    "/",
    "/healthz",
    "/metrics",
    "/favicon.ico",
    "/v1",
)

PUBLIC_PATH_PREFIXES: tuple[str, ...] = (
    "/v1/health",
    "/v1/openapi.json",
    "/v1/docs",
    "/v1/redoc",
    "/v1/captive/",
    "/v1/public/",
    "/v1/auth/login",
    "/v1/auth/nou/login",
    "/v1/auth/customer/otp/",
    "/v1/customer/auth/otp/",
    "/v1/public/webhook/",
    "/v1/webhooks/",
    "/-",  # Next.js dev/DevX probes.
)


# Generated docs pages pull their static assets from the same host.
_PUBLIC_ASSET_PREFIXES: tuple[str, ...] = (
    "/docs/",
    "/redoc/",
)


def is_public_path(path: str) -> bool:
    if path in PUBLIC_EXACT_PATHS:
        return True
    return any(
        path.startswith(prefix)
        for prefix in (*PUBLIC_PATH_PREFIXES, *_PUBLIC_ASSET_PREFIXES)
    )


def extract_token(request: Request) -> str | None:
    header = request.headers.get("Authorization", "")
    if header.lower().startswith("bearer "):
        candidate = header[7:].strip()
        if candidate and not candidate.startswith(("nou_live_", "nou_test_")):
            return candidate
    cookie = request.cookies.get(SESSION_COOKIE_NAME)
    return cookie or None


class AuthenticationMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.principal = None
        if is_public_path(request.url.path) and not request.headers.get("X-API-Key"):
            return await call_next(request)

        # API keys must be verified here, not merely detected. Letting any
        # request with the header through would bypass authentication on
        # routes that do not depend on an API-key-aware dependency.
        if request.headers.get("X-API-Key"):
            from nou.api.deps.auth import _principal_from_api_key

            try:
                request.state.principal = await _principal_from_api_key(request)
            except NouError as exc:
                return problem_response(request, exc)
            except Exception:
                logger.exception(
                    "API key authentication failed",
                    extra={"path": request.url.path},
                )
                return problem_response(
                    request, NouError(ErrorCode.UNAUTHENTICATED)
                )
            return await call_next(request)

        # Errors are returned, never raised: an exception raised inside
        # ``BaseHTTPMiddleware.dispatch`` escapes the exception handlers and
        # would surface as a 500 instead of the intended problem+json body.
        token = extract_token(request)
        if token is None:
            return problem_response(request, NouError(ErrorCode.UNAUTHENTICATED))

        try:
            claims = decode_token(token)
        except TokenError as exc:
            message = str(exc)
            code = (
                ErrorCode.SESSION_EXPIRED
                if "expired" in message
                else ErrorCode.UNAUTHENTICATED
            )
            return problem_response(request, NouError(code))

        try:
            revoked = await get_redis().exists(
                f"{REVOCATION_PREFIX}:{claims.session_id}"
            )
        except (RedisError, OSError, TimeoutError):
            # The session store is unreachable; the JWT is still verified above,
            # so serve the request rather than failing every authenticated call.
            logger.warning(
                "session store unavailable; skipping revocation check",
                extra={"path": request.url.path},
            )
            revoked = 0

        if revoked:
            return problem_response(request, NouError(ErrorCode.SESSION_REVOKED))

        # The subdomain and the token must agree when both are present.
        tenant = getattr(request.state, "tenant", None)
        if (
            claims.tenant_id
            and tenant is not None
            and tenant.subdomain
            and claims.tenant_id != tenant.subdomain
        ):
            # 404, not 403: do not reveal that another tenant's resource exists.
            return problem_response(
                request, NouError(ErrorCode.CROSS_TENANT_FORBIDDEN)
            )

        request.state.principal = claims
        return await call_next(request)
