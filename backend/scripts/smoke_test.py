"""End-to-end smoke test against a running API.

Logs in as the demo ISP owner, the N.O.U. superadmin and a demo subscriber, then
calls every screen's endpoint and reports the status. Exit code is the number of
failures so a broken run is obvious.

Usage (API on 127.0.0.1:8001, demo data seeded):

    ../.venv/Scripts/python.exe scripts/smoke_test.py
"""

from __future__ import annotations

import json
import sys

import httpx

BASE = "http://127.0.0.1:8001"
TENANT = "safarinet"
FAILURES = 0


def check(
    client: httpx.Client,
    method: str,
    path: str,
    *,
    token: str | None = None,
    tenant: str | None = None,
    body: dict | None = None,
    expect: int = 200,
) -> dict:
    global FAILURES
    headers = {"accept": "application/json"}
    if token:
        headers["authorization"] = f"Bearer {token}"
    if tenant:
        headers["x-tenant-slug"] = tenant
    response = client.request(
        method, f"{BASE}{path}", headers=headers, json=body, timeout=30
    )
    ok = response.status_code == expect
    if not ok:
        FAILURES += 1
    detail = ""
    if not ok:
        detail = f"  {response.text[:160]}"
    print(f"{'PASS' if ok else 'FAIL'} {response.status_code:>3} {method:<6} {path}{detail}")
    if not ok:
        return {}
    try:
        return response.json()
    except json.JSONDecodeError:
        return {}


def main() -> int:
    with httpx.Client() as client:
        print("— auth —")
        isp = check(
            client,
            "POST",
            f"/v1/auth/login?tenant={TENANT}",
            body={"email": "owner@safarinet.co.ke", "password": "Demo1234!"},
        )
        isp_token = isp.get("access_token")

        nou = check(
            client,
            "POST",
            "/v1/auth/nou/login",
            body={"email": "admin@nouhb.ke", "password": "Demo1234!"},
        )
        nou_token = nou.get("access_token")

        if not isp_token:
            print("no ISP token: tenant-scoped endpoints cannot be checked")
            return FAILURES

        print("\n— ISP console —")
        for path in [
            "/v1/isp/dashboard",
            "/v1/isp/subscribers?limit=5",
            "/v1/isp/packages",
            "/v1/isp/payment-channels",
            "/v1/isp/routers",
            "/v1/isp/transactions?limit=5",
            "/v1/isp/templates",
            "/v1/isp/settings",
            "/v1/isp/zones",
            "/v1/isp/sites",
            "/v1/isp/at-risk",
            "/v1/isp/refunds",
            "/v1/isp/vouchers",
            "/v1/isp/report/revenue",
            "/v1/isp/campaigns",
        ]:
            check(client, "GET", path, token=isp_token, tenant=TENANT)

        subscribers = check(
            client,
            "GET",
            "/v1/isp/subscribers?limit=1",
            token=isp_token,
            tenant=TENANT,
        )
        first = (subscribers.get("items") or [{}])[0]
        if first.get("id"):
            check(
                client,
                "GET",
                f"/v1/isp/subscribers/{first['id']}",
                token=isp_token,
                tenant=TENANT,
            )
            check(
                client,
                "GET",
                f"/v1/isp/subscribers/{first['id']}/sessions",
                token=isp_token,
                tenant=TENANT,
            )
            msisdn = first.get("msisdn", "")
            check(
                client,
                "GET",
                f"/v1/isp/transactions?msisdn={msisdn}",
                token=isp_token,
                tenant=TENANT,
            )

        print("\n— customer portal —")
        otp = check(
            client,
            "POST",
            "/v1/auth/customer/otp/request",
            tenant=TENANT,
            body={"phone": msisdn},
        )
        code = otp.get("code") or otp.get("debug_code")
        if not code:
            print("  (code not returned; using the mock SMS inbox)")
            inbox = check(client, "GET", "/v1/captive/status/" + msisdn, tenant=TENANT)
            code = inbox.get("otp")
        if code:
            session = check(
                client,
                "POST",
                "/v1/auth/customer/otp/verify",
                tenant=TENANT,
                body={"phone": msisdn, "code": code},
            )
            customer_token = session.get("access_token")
            if customer_token:
                for path in [
                    "/v1/customer/profile",
                    "/v1/customer/subscription",
                    "/v1/customer/payments",
                    "/v1/customer/payment-methods",
                    "/v1/customer/notifications",
                    "/v1/customer/notification-preferences",
                    "/v1/customer/support",
                    "/v1/customer/devices",
                    "/v1/customer/mandate",
                ]:
                    check(
                        client,
                        "GET",
                        path,
                        token=customer_token,
                        tenant=TENANT,
                    )

        print("\n— captive portal —")
        for path in ["/v1/captive/config", f"/v1/captive/status/{msisdn}"]:
            check(client, "GET", path, tenant=TENANT)

        if nou_token:
            print("\n— superadmin —")
            for path in [
                "/v1/superadmin/dashboard",
                "/v1/superadmin/tenants",
                "/v1/superadmin/invoices",
                "/v1/superadmin/plans",
                "/v1/superadmin/revenue",
                "/v1/superadmin/adjustments",
                "/v1/superadmin/disputes",
                "/v1/superadmin/feature-flags",
                "/v1/superadmin/infrastructure/redis",
                "/v1/superadmin/settings/global",
                "/v1/superadmin/filing/periods",
            ]:
                check(client, "GET", path, token=nou_token)

        print("\n— public —")
        check(client, "GET", "/v1/public/tenants", expect=200)
        check(client, "GET", "/v1/public/plans", expect=200)
        check(client, "GET", "/v1/public/report/summary", tenant=TENANT)

    print(f"\n{FAILURES} failure(s)")
    return FAILURES


if __name__ == "__main__":
    sys.exit(main())
