"""Mock SMS inbox on :9002. The API mirrors every outbound SMS here."""

from __future__ import annotations

import time
from typing import Any

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="Mock SMS", version="1.0.0")
INBOX: list[dict[str, Any]] = []

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Mock SMS inbox</title>
<style>
body{{font-family:system-ui;background:#101010;color:#e5e5e5;margin:0;padding:32px}}
h1{{font-size:20px;color:#D6B45C}}
.msg{{background:#1A1A1A;border:1px solid #262626;border-radius:10px;padding:14px;margin:12px 0}}
.meta{{color:#8a8a8a;font-size:12px}}a{{color:#D6B45C}}
</style></head><body>
<h1>Mock SMS inbox — :9002</h1>
<p><a href="/api/messages">JSON</a> · {count} messages</p>{messages}
</body></html>"""


class Inbound(BaseModel):
    tenant_id: str | None = None
    to: str
    body: str
    template: str | None = None
    provider_message_id: str | None = None


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "mock-sms"}


@app.post("/inbox")
async def inbox(payload: Inbound) -> dict[str, Any]:
    message = {
        "id": len(INBOX) + 1,
        "to": payload.to,
        "body": payload.body,
        "template": payload.template,
        "tenant_id": payload.tenant_id,
        "received_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    INBOX.append(message)
    return message


@app.get("/api/messages")
async def messages() -> dict[str, Any]:
    return {"items": INBOX, "count": len(INBOX)}


@app.get("/", response_class=HTMLResponse)
async def dashboard() -> HTMLResponse:
    blocks = "".join(
        f"<div class='msg'><div class='meta'>{m['received_at']} → {m['to']} "
        f"({m.get('template') or 'manual'})</div><div>{m['body']}</div></div>"
        for m in reversed(INBOX[-100:])
    ) or "<p>No messages yet. Run a payment or a reminder sweep.</p>"
    return HTMLResponse(PAGE.format(count=len(INBOX), messages=blocks))


@app.post("/api/reset")
async def reset() -> dict[str, bool]:
    INBOX.clear()
    return {"reset": True}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=9002, log_level="warning")
