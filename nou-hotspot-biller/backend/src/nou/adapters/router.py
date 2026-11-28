"""Read-only router telemetry adapter.

Separate from provisioning: status collection is not a command and must never
create one. A router that is offline reports no snapshot; it is not an error.

Specification: Chapter 11 §11.6, Chapter 15 §15.4.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Protocol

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


class PendingRouterTelemetryAdapter:
    name = "agent"

    async def snapshot(self, tenant_id: str, router_id: str) -> RouterSnapshot | None:
        raise NotImplementedError("router telemetry transport is implemented in Phase 1")

    async def is_reachable(self, tenant_id: str, router_id: str) -> bool:
        raise NotImplementedError("router telemetry transport is implemented in Phase 1")


def build_router_telemetry_adapter() -> RouterTelemetryAdapter:
    if get_settings().is_production:
        return PendingRouterTelemetryAdapter()
    return MockRouterTelemetryAdapter()
