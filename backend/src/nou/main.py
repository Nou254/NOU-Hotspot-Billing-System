"""Application factory.

The API is stateless: sessions live in Redis, financial truth in PostgreSQL, and
the command queue in the database. Multiple replicas are safe.

Specification: system requirements §2.1, Chapter 22 §22.2.
"""

from __future__ import annotations

import hmac
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import RedirectResponse

from nou.api.middleware.auth import AuthenticationMiddleware
from nou.api.middleware.error import install_error_handling
from nou.api.middleware.hardening import (
    CSRFOriginMiddleware,
    RequestBodyLimitMiddleware,
    RequestTimeoutMiddleware,
    SecurityHeadersMiddleware,
)
from nou.api.middleware.rate_limit import RateLimitMiddleware
from nou.api.middleware.request_id import RequestIdMiddleware
from nou.api.middleware.tenant import TenantResolutionMiddleware
from nou.api.openapi import build_openapi_schema
from nou.api.v1.router import api_router
from nou.config import PaymentAdapterName, get_settings
from nou.core.database import dispose_engines
from nou.core.observability.logging import configure_logging
from nou.core.observability.metrics import http_requests_in_flight, render_metrics
from nou.core.observability.tracing import setup_tracing
from nou.core.redis import close_redis

logger = logging.getLogger(__name__)


def _assert_production_adapters() -> None:
    settings = get_settings()
    if not settings.is_production:
        return
    if settings.payment_adapter is PaymentAdapterName.MOCK:
        raise RuntimeError("the mock payment adapter is forbidden in production")
    if settings.notification_adapter.value == "mock":
        raise RuntimeError("the mock notification adapter is forbidden in production")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    _assert_production_adapters()
    logger.info(
        "api starting",
        extra={"environment": get_settings().environment.value, "version": "0.1.0"},
    )
    setup_tracing(app)
    yield
    await dispose_engines()
    await close_redis()
    logger.info("api stopped")


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()

    app = FastAPI(
        title="N.O.U. Hotspot Biller API",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/v1/docs" if not settings.is_production else None,
        redoc_url=None,
        openapi_url=None if settings.is_production else "/v1/openapi.json",
    )
    app.openapi = lambda: build_openapi_schema(app)  # type: ignore[method-assign]

    install_error_handling(app)

    # Added first = innermost. Execution order is the reverse of this block:
    # Security headers → CSRF → CORS → Request ID → Tenant → Auth →
    # body limit → timeout → rate limit → route.
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestTimeoutMiddleware)
    app.add_middleware(RequestBodyLimitMiddleware)
    app.add_middleware(AuthenticationMiddleware)
    app.add_middleware(TenantResolutionMiddleware)
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(GZipMiddleware, minimum_size=1024)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "Idempotency-Key",
            "X-Request-Id",
            "X-API-Key",
        ],
        expose_headers=[
            "X-Request-Id",
            "X-RateLimit-Limit",
            "X-RateLimit-Remaining",
            "Retry-After",
        ],
        max_age=600,
    )
    app.add_middleware(CSRFOriginMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)

    app.include_router(api_router)

    @app.get("/metrics", include_in_schema=False)
    async def metrics(request: Request) -> Response:
        settings = get_settings()
        if not settings.metrics_enabled:
            return Response(status_code=404)
        if settings.metrics_token:
            supplied = request.headers.get("X-Metrics-Token", "")
            if not supplied:
                header = request.headers.get("Authorization", "")
                supplied = header[7:].strip() if header.lower().startswith("bearer ") else ""
            if not hmac.compare_digest(supplied, settings.metrics_token):
                return Response(status_code=404)
        elif settings.is_production:
            # Production startup rejects this combination; the guard here keeps
            # a misconfigured reload from exposing metrics.
            return Response(status_code=404)
        payload, content_type = render_metrics()
        return Response(content=payload, media_type=content_type)

    @app.get("/", include_in_schema=False)
    async def root() -> RedirectResponse:
        target = "/v1/docs" if not settings.is_production else settings.api_public_url
        return RedirectResponse(url=target, status_code=307)

    @app.get("/healthz", include_in_schema=False)
    async def healthz() -> Response:
        """Process liveness for container and load-balancer probes."""
        return Response(content="ok", media_type="text/plain")

    @app.middleware("http")
    async def count_in_flight(request: Request, call_next):  # type: ignore[no-untyped-def]
        http_requests_in_flight.inc()
        try:
            return await call_next(request)
        finally:
            http_requests_in_flight.dec()

    return app


app = create_app()
