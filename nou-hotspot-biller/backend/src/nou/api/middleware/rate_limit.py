"""Rate-limit middleware.

Applies the IP and tenant buckets on every request, plus the endpoint-specific
buckets (OTP, login, payment initiation, callbacks) by path. Response headers
carry the most restrictive bucket.

Specification: Chapter 22 §22.7.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import Request
from redis.exceptions import RedisError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from nou.config import get_settings
from nou.core.errors import ErrorCode, NouError, problem_response
from nou.core.observability.metrics import http_errors_total
from nou.core.rate_limit import RateLimiter
from nou.core.redis import get_rate_limit_redis

logger = logging.getLogger(__name__)

_EXEMPT_PREFIXES = ("/v1/health", "/metrics", "/v1/openapi.json")

# After the limiter store fails, skip it for a while instead of paying the
# connection timeout on every single request.
_UNAVAILABLE_COOLDOWN_SECONDS = 15.0


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def buckets_for(request: Request) -> list[tuple[str, str]]:
    path = request.url.path
    ip = client_ip(request)
    checks: list[tuple[str, str]] = [("ip_default", ip)]
    tenant = getattr(request.state, "tenant", None)
    if tenant is not None and tenant.subdomain:
        checks.append(("tenant_default", tenant.subdomain))
    principal = getattr(request.state, "principal", None)
    if principal is not None:
        checks.append(("user_default", principal.subject))

    if path.endswith("/auth/otp/request"):
        phone = request.query_params.get("phone") or ip
        checks.append(("auth_otp", phone))
    elif path.endswith("/auth/login"):
        checks.append(("auth_login", f"{ip}:{request.query_params.get('email', '')}"))
    elif path.endswith("/captive/payment/initiate"):
        checks.append(("payment_initiate", ip))
    elif "/webhooks/payment" in path:
        checks.append(("payment_callback", ip))
    return checks


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: object) -> None:
        super().__init__(app)  # type: ignore[arg-type]
        self._limiter_down_until = 0.0

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        settings = get_settings()
        if not settings.rate_limit_enabled or request.url.path.startswith(_EXEMPT_PREFIXES):
            return await call_next(request)

        if time.monotonic() < self._limiter_down_until:
            return await call_next(request)

        limiter = RateLimiter(get_rate_limit_redis())
        try:
            decision = await limiter.check_all(buckets_for(request))
        except (RedisError, OSError, TimeoutError):
            # Fail open: an outage of the limiter store must not reject traffic.
            self._limiter_down_until = time.monotonic() + _UNAVAILABLE_COOLDOWN_SECONDS
            logger.warning(
                "rate limiter store unavailable; allowing requests",
                extra={"path": request.url.path},
            )
            return await call_next(request)

        if not decision.allowed:
            http_errors_total.labels(
                method=request.method,
                endpoint=request.url.path,
                error_code=ErrorCode.RATE_LIMITED.value,
            ).inc()
            # Returned rather than raised: exceptions from BaseHTTPMiddleware
            # dispatch bypass the problem+json exception handlers.
            return problem_response(
                request,
                NouError(
                    ErrorCode.RATE_LIMITED,
                    detail="The rate limit for this endpoint has been exceeded.",
                    headers=decision.headers,
                ),
            )

        response = await call_next(request)
        for key, value in decision.headers.items():
            response.headers.setdefault(key, value)
        return response
