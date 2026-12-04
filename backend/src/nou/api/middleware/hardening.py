"""Edge hardening: request size, request timeout and response headers.

The reverse proxy terminates TLS, but the application still enforces limits so
a misconfigured or bypassed proxy cannot turn a small request into unbounded
memory or handler time.

Specification: Chapter 22 §22.6, Chapter 23 §23.4.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from nou.config import get_settings
from nou.core.errors import ErrorCode, NouError, problem_response

logger = logging.getLogger(__name__)

_BODY_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


class RequestBodyLimitMiddleware(BaseHTTPMiddleware):
    """Reject declared or actual bodies above the configured limit."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.method not in _BODY_METHODS:
            return await call_next(request)

        limit = get_settings().max_request_body_bytes
        declared = request.headers.get("content-length")
        if declared is not None:
            try:
                if int(declared) > limit:
                    return problem_response(
                        request,
                        NouError(
                            ErrorCode.PAYLOAD_TOO_LARGE,
                            detail="The request body is too large.",
                        ),
                    )
            except ValueError:
                return problem_response(
                    request,
                    NouError(ErrorCode.VALIDATION_FAILED, detail="Invalid Content-Length."),
                )

        # Read in bounded chunks so a chunked request without Content-Length
        # cannot allocate unbounded memory before the check.
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > limit:
                return problem_response(
                    request,
                    NouError(
                        ErrorCode.PAYLOAD_TOO_LARGE,
                        detail="The request body is too large.",
                    ),
                )
        # Starlette caches ``_body`` for the downstream handler; setting it here
        # avoids reading the same stream twice.
        request._body = bytes(body)
        return await call_next(request)


class RequestTimeoutMiddleware(BaseHTTPMiddleware):
    """Bound handler time so a stuck dependency cannot pin a worker forever."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        timeout = get_settings().request_timeout_seconds
        try:
            async with asyncio.timeout(timeout):
                return await call_next(request)
        except TimeoutError:
            logger.warning("request timed out", extra={"path": request.url.path})
            return problem_response(
                request,
                NouError(
                    ErrorCode.SERVICE_UNAVAILABLE,
                    detail="The request took too long. Try again.",
                    headers={"Retry-After": "5"},
                ),
            )


class CSRFOriginMiddleware(BaseHTTPMiddleware):
    """Reject cross-origin browser writes before they reach a handler.

    Cookie authentication already uses SameSite=Lax, but an explicit Origin
    check is defence in depth for state-changing requests. Requests without an
    Origin header (server-to-server API clients) are unaffected.
    """

    _UNSAFE = frozenset({"POST", "PUT", "PATCH", "DELETE"})

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.method not in self._UNSAFE:
            return await call_next(request)
        origin = request.headers.get("origin")
        if not origin:
            return await call_next(request)

        settings = get_settings()
        if origin in settings.allowed_origins:
            return await call_next(request)
        origin_host = origin.split("://", 1)[-1].split("/", 1)[0]
        request_host = request.headers.get("host", "")
        if origin_host and origin_host == request_host:
            return await call_next(request)
        logger.warning(
            "cross-origin write rejected",
            extra={"origin": origin, "path": request.url.path},
        )
        return problem_response(
            request,
            NouError(ErrorCode.FORBIDDEN, detail="Cross-origin request rejected."),
        )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Set conservative browser security headers on every response."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        settings = get_settings()
        if not settings.security_headers_enabled:
            return response

        headers = response.headers
        headers.setdefault("X-Content-Type-Options", "nosniff")
        headers.setdefault("X-Frame-Options", "DENY")
        headers.setdefault("Referrer-Policy", "no-referrer")
        headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), payment=()",
        )
        headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        # The API serves JSON only. Swagger UI is only mounted outside
        # production and uses its own asset policy.
        if not request.url.path.startswith(("/v1/docs", "/v1/redoc")):
            headers.setdefault(
                "Content-Security-Policy",
                "default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
            )
        if request.url.path.startswith(("/v1/", "/metrics")):
            headers.setdefault("Cache-Control", "no-store")
        if settings.is_production:
            headers.setdefault(
                "Strict-Transport-Security",
                f"max-age={settings.hsts_seconds}; includeSubDomains",
            )
        return response
