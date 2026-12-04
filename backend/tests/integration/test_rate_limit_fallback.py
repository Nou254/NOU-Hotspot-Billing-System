"""The rate limiter must cap traffic when its Redis store is unavailable.

Before the audit the middleware failed open on a Redis error, so an outage
removed the only application-level defence against a flood. These tests assert
the per-process fallback keeps enforcing the buckets, returns the normal
``429`` contract, and retries the store only after a cooldown.

Specification: Chapter 22 §22.7.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from redis.exceptions import ConnectionError as RedisConnectionError
from starlette.requests import Request

from nou.api.middleware import rate_limit as rate_limit_module
from nou.api.middleware.rate_limit import RateLimitMiddleware

pytestmark = pytest.mark.integration

_PATH = "/v1/auth/customer/otp/request"


def _build_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(RateLimitMiddleware)

    @app.post(_PATH)
    async def otp_request(request: Request) -> dict[str, str]:
        del request
        return {"status": "accepted"}

    return app


@pytest.fixture(autouse=True)
def enforced(monkeypatch: pytest.MonkeyPatch) -> None:
    """Enable the limiter; the repository-root .env disables it locally."""
    settings = SimpleNamespace(rate_limit_enabled=True, trusted_proxy_hops=0)
    monkeypatch.setattr(rate_limit_module, "get_settings", lambda: settings)


@pytest.fixture()
def redis_down(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Make the shared limiter behave exactly like an unreachable Redis."""
    attempts: list[str] = []

    async def _unavailable(self: Any, checks: list[tuple[str, str]]) -> object:
        del self, checks
        attempts.append("check")
        raise RedisConnectionError("redis is down")

    monkeypatch.setattr(rate_limit_module.RateLimiter, "check_all", _unavailable)
    return attempts


async def test_redis_outage_still_returns_429_with_retry_after(
    redis_down: list[str],
) -> None:
    transport = httpx.ASGITransport(app=_build_app())
    payload = {"phone": "+254700000001"}

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # The auth_otp bucket holds one request per identifier, so the second
        # call is refused by the local fallback instead of reaching the route.
        first = await client.post(_PATH, json=payload)
        second = await client.post(_PATH, json=payload)

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json()["error_code"] == "RATE_LIMITED"
    assert int(second.headers["Retry-After"]) >= 1
    # The outage sets a cooldown, so the dead store is not retried every time.
    assert len(redis_down) == 1


async def test_store_is_retried_after_the_cooldown(
    redis_down: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = SimpleNamespace(now=1_000.0)
    monkeypatch.setattr(
        rate_limit_module,
        "time",
        SimpleNamespace(monotonic=lambda: clock.now),
    )
    transport = httpx.ASGITransport(app=_build_app())
    payload = {"phone": "+254700000002"}

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post(_PATH, json=payload)
        await client.post(_PATH, json=payload)
        assert len(redis_down) == 1

        clock.now += 16.0
        await client.post(_PATH, json=payload)

    assert len(redis_down) == 2
