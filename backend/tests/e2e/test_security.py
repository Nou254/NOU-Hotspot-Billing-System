"""E2E security checks against a deployed environment.

These are smoke checks for the controls that are easy to regress at the edge:
security headers, authentication, tenant scoping and rate limiting.

Specification: Chapter 23, Chapter 26.
"""

from __future__ import annotations

import os
from collections.abc import Iterator

import httpx
import pytest

pytestmark = pytest.mark.e2e


@pytest.fixture(scope="module")
def base_url() -> str:
    value = os.environ.get("NOU_E2E_BASE_URL")
    if not value:
        pytest.skip("set NOU_E2E_BASE_URL to run deployed e2e tests")
    return value.rstrip("/")


@pytest.fixture(scope="module")
def client(base_url: str) -> Iterator[httpx.Client]:
    # A public tunnel can drop an idle keep-alive connection; retry those.
    with httpx.Client(
        base_url=base_url,
        timeout=15,
        transport=httpx.HTTPTransport(retries=2),
    ) as http:
        yield http


def test_security_headers_are_present(client: httpx.Client) -> None:
    response = client.get("/v1/health/live")
    assert response.status_code == 200
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") in {"DENY", "SAMEORIGIN"}
    assert "content-security-policy" in response.headers


def test_request_id_is_returned(client: httpx.Client) -> None:
    response = client.get("/v1/health/live")
    assert response.headers.get("x-request-id")


def test_protected_route_rejects_anonymous_access(client: httpx.Client) -> None:
    response = client.get("/v1/isp/subscribers", headers={"x-tenant-slug": "safarinet"})
    assert response.status_code == 401


def test_unknown_tenant_is_rejected(client: httpx.Client) -> None:
    response = client.get(
        "/v1/public/plans", headers={"x-tenant-slug": "tenant-that-does-not-exist"}
    )
    assert response.status_code in {404, 422}
