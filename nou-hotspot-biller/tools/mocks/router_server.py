"""Mock router agent on :9003.

Shows the commands it has received and the health it reports. The real agent
speaks the same command shape over the WireGuard tunnel.
"""

from __future__ import annotations

import time
from typing import Any

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="Mock Router Agent", version="1.0.0")
COMMANDS: list[dict[str, Any]] = []

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Mock router</title>
<style>
body{{font-family:ui-monospace,monospace;background:#0b1120;color:#cbd5e1;margin:0;padding:32px}}
h1{{font-size:18px;color:#38bdf8}}table{{width:100%;border-collapse:collapse;margin-top:16px}}
td,th{{padding:8px;border-bottom:1px solid #1e293b;text-align:left;font-size:12px}}
.online{{color:#4ade80}}
</style></head><body>
<h1>Mock router agent — :9003</h1>
<p>Status <span class="online">online</span> · uptime 86400s · firmware mock-1.0.0</p>
<table><tr><th>Time</th><th>Router</th><th>Command</th><th>Type</th><th>Payload</th></tr>{rows}</table>
</body></html>"""


class Command(BaseModel):
    command_id: str
    tenant_id: str
    router_id: str
    command_type: str
    payload: dict[str, Any] = {}


@app.get("/health")
async def health() -> dict[str, Any]:
    return {"status": "ok", "service": "mock-router", "uptime_seconds": 86_400}


@app.post("/commands")
async def receive(command: Command) -> dict[str, Any]:
    COMMANDS.append(
        {
            "command_id": command.command_id,
            "router_id": command.router_id,
            "command_type": command.command_type,
            "payload": command.payload,
            "received_at": time.strftime("%H:%M:%S"),
        }
    )
    return {"outcome": "applied", "command_id": command.command_id, "applied_at": int(time.time())}


@app.get("/commands")
async def list_commands() -> dict[str, Any]:
    return {"items": COMMANDS[-200:], "count": len(COMMANDS)}


@app.get("/", response_class=HTMLResponse)
async def dashboard() -> HTMLResponse:
    rows = "".join(
        f"<tr><td>{c['received_at']}</td><td>{c['router_id']}</td><td>{c['command_id']}</td>"
        f"<td>{c['command_type']}</td><td>{c['payload']}</td></tr>"
        for c in reversed(COMMANDS[-100:])
    ) or "<tr><td colspan='5'>No commands received</td></tr>"
    return HTMLResponse(PAGE.format(rows=rows))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=9003, log_level="warning")
