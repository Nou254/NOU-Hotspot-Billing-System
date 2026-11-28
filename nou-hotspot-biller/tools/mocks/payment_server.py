"""Mock payment provider on :9001.

The dashboard lists initiated transactions and a "Pay" button POSTs the callback
the real provider would send, so the money loop can be driven by hand.

Run: ``uv run python tools/mocks/payment_server.py``
"""

from __future__ import annotations

import json
import os
import time
import uuid
from typing import Any

import httpx
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel

API_BASE = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000")
app = FastAPI(title="Mock Payment Provider", version="1.0.0")
TRANSACTIONS: dict[str, dict[str, Any]] = {}

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Mock payments</title>
<style>
body{{font-family:system-ui;background:#0f172a;color:#e2e8f0;margin:0;padding:32px}}
h1{{font-size:20px}}table{{width:100%;border-collapse:collapse;margin-top:16px}}
td,th{{padding:10px;text-align:left;border-bottom:1px solid #1e293b;font-size:13px}}
button{{background:#087EAD;border:0;color:#fff;padding:6px 12px;border-radius:6px;cursor:pointer}}
input{{background:#1e293b;border:1px solid #334155;color:#e2e8f0;padding:6px;border-radius:6px}}
code{{color:#D6B45C}}.ok{{color:#4ade80}}.pending{{color:#facc15}}
</style></head><body>
<h1>Mock payment provider — :9001</h1>
<p>Send a charge, then trigger the callback the provider would send.</p>
<form method="post" action="/charge">
  <input name="phone" placeholder="+254712345004" value="+254712345004">
  <input name="amount_minor" placeholder="250000" value="250000">
  <input name="account_reference" placeholder="NOU123" value="NOU-DEMO">
  <button>Charge</button>
</form>
<table><tr><th>Txn</th><th>Amount</th><th>Reference</th><th>Status</th><th></th></tr>
{rows}
</table></body></html>"""


class Charge(BaseModel):
    phone: str
    amount_minor: int
    account_reference: str = "NOU-DEMO"


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "mock-payment"}


@app.get("/", response_class=HTMLResponse)
async def dashboard() -> HTMLResponse:
    rows = "".join(
        f"<tr><td><code>{txn}</code></td><td>{data['amount_minor']}</td>"
        f"<td>{data['account_reference']}</td>"
        f"<td class='{data['status']}'>{data['status']}</td>"
        f"<td><form method='post' action='/simulate/{txn}'><button>Pay</button></form>"
        f"<form method='post' action='/simulate/{txn}?outcome=failed'><button>Fail</button></form></td></tr>"
        for txn, data in sorted(TRANSACTIONS.items(), reverse=True)
    ) or "<tr><td colspan='5'>No charges yet</td></tr>"
    return HTMLResponse(PAGE.format(rows=rows))


@app.post("/charge")
async def charge_form(
    phone: str = Form(...), amount_minor: int = Form(...), account_reference: str = Form("NOU-DEMO")
) -> RedirectResponse:
    await create_charge(Charge(phone=phone, amount_minor=amount_minor, account_reference=account_reference))
    return RedirectResponse("/", status_code=303)


@app.post("/api/charge")
async def create_charge(payload: Charge) -> dict[str, Any]:
    txn = f"MOCK-{uuid.uuid4().hex[:12].upper()}"
    TRANSACTIONS[txn] = {
        "provider_txn_id": txn,
        "amount_minor": payload.amount_minor,
        "account_reference": payload.account_reference,
        "phone": payload.phone,
        "status": "pending",
        "created_at": time.time(),
    }
    return TRANSACTIONS[txn]


def _callback_body(txn: str, outcome: str) -> dict[str, Any]:
    data = TRANSACTIONS[txn]
    return {
        "provider_txn_id": txn,
        "status": outcome,
        "amount_minor": data["amount_minor"],
        "account_reference": data["account_reference"],
        "occurred_at": int(time.time()),
    }


async def _deliver(txn: str, outcome: str, tenant: str) -> dict[str, Any]:
    body = _callback_body(txn, outcome)
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(
            f"{API_BASE}/v1/webhooks/payment/callback",
            params={"tenant": tenant},
            json=body,
            headers={"X-Mock-Signature": "local"},
        )
    TRANSACTIONS[txn]["status"] = outcome if response.status_code < 400 else "error"
    return {"callback_status": response.status_code, "response": response.text[:500], "sent": body}


@app.post("/simulate/{provider_txn_id}")
async def simulate(
    provider_txn_id: str, outcome: str = "succeeded", tenant: str = "safarinet"
) -> RedirectResponse:
    await _deliver(provider_txn_id, outcome, tenant)
    return RedirectResponse("/", status_code=303)


@app.post("/api/simulate/{provider_txn_id}")
async def simulate_api(
    provider_txn_id: str, outcome: str = "succeeded", tenant: str = "safarinet"
) -> dict[str, Any]:
    if provider_txn_id not in TRANSACTIONS:
        return {"error": "unknown transaction"}
    return await _deliver(provider_txn_id, outcome, tenant)


@app.get("/api/transactions")
async def transactions() -> dict[str, Any]:
    return {"items": list(TRANSACTIONS.values())}


@app.post("/api/reset")
async def reset() -> dict[str, bool]:
    TRANSACTIONS.clear()
    return {"reset": True}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=9001, log_level="warning")
