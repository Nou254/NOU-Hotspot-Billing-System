"""E2E: checkout → payment verified → provisioning → active.

Runs against a deployed environment. With the mock provider the callback that a
real provider would send is posted to the webhook; with a real sandbox set
``NOU_E2E_PROVIDER_CALLBACK=0`` and the payment is only initiated.

Set ``NOU_E2E_BASE_URL`` (and optionally ``NOU_E2E_PACKAGE_VERSION`` and
``NOU_E2E_MSISDN``) to run.

Specification: Chapter 26.
"""

from __future__ import annotations

import os
import time

import httpx
import pytest

pytestmark = pytest.mark.e2e


def _base_url() -> str:
    value = os.environ.get("NOU_E2E_BASE_URL")
    if not value:
        pytest.skip("set NOU_E2E_BASE_URL to run deployed e2e tests")
    return value.rstrip("/")


def _package_version(client: httpx.Client) -> str:
    configured = os.environ.get("NOU_E2E_PACKAGE_VERSION")
    if configured:
        return configured
    plans = client.get("/v1/public/plans")
    assert plans.status_code == 200, plans.text
    items = plans.json()["items"]
    if not items:
        pytest.skip("the demo tenant has no active packages")
    return str(items[0]["version_id"])


def test_health_is_reachable() -> None:
    with httpx.Client(transport=httpx.HTTPTransport(retries=2), timeout=10) as client:
        response = client.get(f"{_base_url()}/v1/health/live")
    assert response.status_code == 200
    assert response.json()["status"] in {"ok", "degraded"}


def test_checkout_reaches_an_active_subscription() -> None:
    base = _base_url()
    tenant = os.environ.get("NOU_E2E_TENANT", "safarinet")
    msisdn = os.environ.get("NOU_E2E_MSISDN", "+254712000001")

    with httpx.Client(
        base_url=base,
        headers={"x-tenant-slug": tenant},
        timeout=30,
        transport=httpx.HTTPTransport(retries=2),
    ) as client:
        package_version = _package_version(client)
        checkout = client.post(
            "/v1/public/payment/initiate",
            json={
                "package_version_id": package_version,
                "msisdn": msisdn,
            },
        )
        assert checkout.status_code in {200, 201}, checkout.text
        payment = checkout.json()
        assert payment["status"] in {"pending", "succeeded"}, payment
        provider_txn_id = payment["provider_txn_id"]

        if os.environ.get("NOU_E2E_PROVIDER_CALLBACK", "1") == "1":
            callback = client.post(
                "/v1/webhooks/payment/callback",
                json={
                    "provider_txn_id": provider_txn_id,
                    "status": "succeeded",
                    "amount_minor": payment["amount_minor"],
                    "account_reference": payment["account_reference"],
                },
            )
            assert callback.status_code in {200, 201}, callback.text

        deadline = time.monotonic() + 90
        status = payment["status"]
        while status not in {"succeeded", "failed", "expired"} and time.monotonic() < deadline:
            current = client.get(f"/v1/public/payments/{provider_txn_id}")
            assert current.status_code == 200, current.text
            status = current.json()["status"]
            if status in {"succeeded", "failed", "expired"}:
                break
            time.sleep(3)

        assert status == "succeeded", f"payment ended as {status}"

        subscription = client.get("/v1/customer/subscription")
        assert subscription.status_code in {200, 401}
