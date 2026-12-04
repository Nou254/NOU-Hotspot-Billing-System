"""Read-only router telemetry adapter.

Separate from provisioning: status collection is not a command and must never
create one. A router that is offline reports no snapshot; it is not an error.

Specification: Chapter 11 §11.6, Chapter 15 §15.4.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

from nou.config import get_settings


@dataclass(frozen=True, slots=True)
class RouterSnapshot:
    router_id: str
    tenant_id: str
    collected_at_epoch: int
    uptime_seconds: int
    active_sessions: int
    cpu_percent: float
    memory_percent: float
    firmware_version: str
    raw: dict[str, Any] = field(default_factory=dict)


class RouterTelemetryAdapter(Protocol):
    name: str

    async def snapshot(self, tenant_id: str, router_id: str) -> RouterSnapshot | None: ...

    async def is_reachable(self, tenant_id: str, router_id: str) -> bool: ...


class MockRouterTelemetryAdapter:
    name = "mock"

    async def snapshot(self, tenant_id: str, router_id: str) -> RouterSnapshot | None:
        return RouterSnapshot(
            router_id=router_id,
            tenant_id=tenant_id,
            collected_at_epoch=int(time.time()),
            uptime_seconds=86_400,
            active_sessions=0,
            cpu_percent=12.5,
            memory_percent=31.0,
            firmware_version="mock-1.0.0",
            raw={"mock": True},
        )

    async def is_reachable(self, tenant_id: str, router_id: str) -> bool:
        return True


class AgentRouterTelemetryAdapter:
    """Read-only telemetry from the router agent over the tunnel.

    ``GET {agent_base_url}/v1/telemetry?router_id=…`` signed with
    ``X-Agent-Signature``. An unreachable router returns ``None`` — it is not an
    error, because a router being offline is a normal operational state
    (Chapter 11 §11.6).
    """

    name = "agent"

    def __init__(self, *, base_url: str, shared_secret: str | None) -> None:
        self.base_url = base_url.rstrip("/")
        self.shared_secret = shared_secret or ""

    def _sign(self, payload: bytes) -> str:
        return hmac.new(self.shared_secret.encode(), payload, hashlib.sha256).hexdigest()

    async def snapshot(self, tenant_id: str, router_id: str) -> RouterSnapshot | None:
        async with httpx.AsyncClient(timeout=httpx.Timeout(6.0)) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/v1/telemetry",
                    params={"router_id": router_id},
                    headers={"X-Agent-Signature": self._sign(router_id.encode())},
                )
            except httpx.HTTPError:
                return None
        if response.status_code >= 400:
            return None
        body = response.json() if response.content else {}
        return RouterSnapshot(
            router_id=router_id,
            tenant_id=tenant_id,
            collected_at_epoch=int(body.get("collected_at", time.time())),
            uptime_seconds=int(body.get("uptime_seconds", 0)),
            active_sessions=int(body.get("active_sessions", 0)),
            cpu_percent=float(body.get("cpu_percent", 0.0)),
            memory_percent=float(body.get("memory_percent", 0.0)),
            firmware_version=str(body.get("firmware_version", "unknown")),
            raw=body,
        )

    async def is_reachable(self, tenant_id: str, router_id: str) -> bool:
        return await self.snapshot(tenant_id, router_id) is not None


def build_router_telemetry_adapter() -> RouterTelemetryAdapter:
    settings = get_settings()
    if settings.agent_base_url:
        return AgentRouterTelemetryAdapter(
            base_url=settings.agent_base_url,
            shared_secret=settings.agent_shared_secret or settings.enrollment_hmac_key,
        )
    if settings.is_production:
        raise RuntimeError("AGENT_BASE_URL must be configured in production")
    return MockRouterTelemetryAdapter()
