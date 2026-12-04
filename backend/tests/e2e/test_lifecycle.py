"""E2E: subscription lifecycle endpoints behave as specified.

These checks use a deployed environment and the seeded demo tenant.

Specification: Chapter 5, Chapter 26.
"""

from __future__ import annotations

import os
from collections.abc import Iterator

import httpx
import pytest

pytestmark = pytest.mark.e2e


@pytest.fixture(scope="module")
def client() -> Iterator[httpx.Client]:
    base = os.environ.get("NOU_E2E_BASE_URL")
    if not base:
        pytest.skip("set NOU_E2E_BASE_URL to run deployed e2e tests")
    with httpx.Client(
        base_url=base.rstrip("/"),
        headers={"x-tenant-slug": os.environ.get("NOU_E2E_TENANT", "safarinet")},
        timeout=30,
        transport=httpx.HTTPTransport(retries=2),
    ) as http:
        yield http


def test_subscription_requires_authentication(client: httpx.Client) -> None:
    response = client.get("/v1/customer/subscription")
    assert response.status_code == 401
    body = response.json()
    assert body["type"].endswith("unauthenticated")


def test_public_packages_are_listed(client: httpx.Client) -> None:
    response = client.get("/v1/public/plans")
    assert response.status_code == 200
    assert isinstance(response.json()["items"], list)


def test_unknown_package_is_not_purchasable(client: httpx.Client) -> None:
    response = client.post(
        "/v1/public/payment/initiate",
        json={
            "package_version_id": "00000000-0000-0000-0000-000000000000",
            "msisdn": "+254712000001",
        },
    )
    assert response.status_code in {404, 409, 422}


def test_health_does_not_leak_configuration(client: httpx.Client) -> None:
    response = client.get("/v1/health/live")
    assert response.status_code == 200
    text = response.text.lower()
    assert "password" not in text
    assert "secret" not in text
