"""Security hardening tests.

These exercise the controls added after the audit: cookie lifetime, API-key
fail-closed authentication, response headers and request-size rejection.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from starlette.responses import Response

from nou.api.cookies import clear_session_cookie, set_session_cookie
from nou.core.errors import ErrorCode, NouError

pytestmark = pytest.mark.unit


def _cookie_header(response: Response) -> str:
    values = response.headers.getlist("set-cookie")
    assert values
    return values[0]


def test_session_cookie_expires_with_the_token() -> None:
    response = Response()
    expires_at = datetime.now(UTC) + timedelta(hours=2)
    set_session_cookie(response, "signed-token", expires_at)
    header = _cookie_header(response).lower()
    assert "nou_session=signed-token" in header
    assert "max-age=" in header
    assert "expires=" in header
    assert "httponly" in header
    assert "samesite=lax" in header
    assert "path=/" in header


def test_clear_cookie_expires_immediately() -> None:
    response = Response()
    clear_session_cookie(response)
    header = _cookie_header(response).lower()
    assert "nou_session=" in header
    assert "max-age=0" in header
    assert "expires=thu, 01 jan 1970" in header
    assert "httponly" in header


@pytest.mark.asyncio
async def test_fake_api_key_is_rejected_before_the_route(
    app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def reject(_request: Any) -> None:
        raise NouError(ErrorCode.UNAUTHENTICATED)

    monkeypatch.setattr("nou.api.deps.auth._principal_from_api_key", reject)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/v1/isp/subscribers", headers={"X-API-Key": "nou_live_forged"}
        )
    assert response.status_code == 401
    assert response.json()["error_code"] == "UNAUTHENTICATED"


@pytest.mark.asyncio
async def test_security_headers_are_applied(app: Any) -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/v1/health/live")
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "content-security-policy" in response.headers
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.asyncio
async def test_cross_origin_write_is_rejected(app: Any) -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/public/checkout",
            json={},
            headers={"origin": "https://evil.example"},
        )
    assert response.status_code == 403
    assert response.json()["error_code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_oversized_request_body_is_rejected(app: Any) -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/public/checkout",
            content=b"x" * (6 * 1024 * 1024),
            headers={"content-type": "application/json"},
        )
    assert response.status_code == 413
    assert response.json()["error_code"] == "PAYLOAD_TOO_LARGE"
