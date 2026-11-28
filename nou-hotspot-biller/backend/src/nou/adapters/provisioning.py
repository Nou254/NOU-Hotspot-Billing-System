"""Router command adapter contract and the local mock.

The API never talks to a router directly. It writes a command row, enqueues the
command id, and the worker dispatches through this adapter to the tenant's router
agent over the WireGuard tunnel. ``command_id`` is the agent's idempotency key.

Specification: Chapter 11 §11.4, Chapter 12 §12.5–12.6.
"""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol


class CommandType(StrEnum):
    ACTIVATE = "activate"
    SUSPEND = "suspend"
    RESUME = "resume"
    DISCONNECT = "disconnect"
    UPDATE_PLAN = "update_plan"
    SYNC = "sync"


class CommandOutcome(StrEnum):
    DISPATCHED = "dispatched"
    APPLIED = "applied"
    FAILED = "failed"
    EXPIRED = "expired"


@dataclass(frozen=True, slots=True)
class ProvisioningCommand:
    command_id: str
    tenant_id: str
    router_id: str
    command_type: CommandType
    payload: dict[str, Any]
    expires_at_epoch: int
    attempt: int = 1
    metadata: dict[str, str] = field(default_factory=dict)

    def is_expired(self, *, now: int | None = None) -> bool:
        return (now or int(time.time())) >= self.expires_at_epoch

    def idempotency_key(self) -> str:
        return f"{self.router_id}:{self.command_id}"


@dataclass(frozen=True, slots=True)
class CommandResult:
    command_id: str
    outcome: CommandOutcome
    applied_at_epoch: int | None
    detail: str | None = None
    router_response: dict[str, Any] = field(default_factory=dict)


class ProvisioningAdapter(Protocol):
    name: str

    async def dispatch(self, command: ProvisioningCommand) -> CommandResult: ...

    async def health(self, tenant_id: str, router_id: str) -> bool: ...


class MockProvisioningAdapter:
    """Records commands; never contacts a router."""

    name = "mock"

    def __init__(self, *, apply_immediately: bool = True) -> None:
        self.commands: dict[str, ProvisioningCommand] = {}
        self.results: dict[str, CommandResult] = {}
        self.apply_immediately = apply_immediately

    async def dispatch(self, command: ProvisioningCommand) -> CommandResult:
        if command.command_id in self.results:
            return self.results[command.command_id]
        self.commands[command.command_id] = command

        if command.is_expired():
            result = CommandResult(
                command_id=command.command_id,
                outcome=CommandOutcome.EXPIRED,
                applied_at_epoch=None,
                detail="command TTL elapsed before dispatch",
            )
        elif self.apply_immediately:
            result = CommandResult(
                command_id=command.command_id,
                outcome=CommandOutcome.APPLIED,
                applied_at_epoch=int(time.time()),
                router_response={"mock": True, "type": command.command_type.value},
            )
        else:
            result = CommandResult(
                command_id=command.command_id,
                outcome=CommandOutcome.DISPATCHED,
                applied_at_epoch=None,
            )
        self.results[command.command_id] = result
        return result

    async def health(self, tenant_id: str, router_id: str) -> bool:
        return True


class PendingProvisioningAdapter:
    name = "agent"

    async def dispatch(self, command: ProvisioningCommand) -> CommandResult:
        raise NotImplementedError(
            "router agent transport is implemented in Phase 1 (WireGuard + mTLS)"
        )

    async def health(self, tenant_id: str, router_id: str) -> bool:
        raise NotImplementedError("router agent transport is implemented in Phase 1")


def new_command_id() -> str:
    return f"cmd_{secrets.token_hex(12)}"


def build_provisioning_adapter() -> ProvisioningAdapter:
    if get_settings().is_production:
        return PendingProvisioningAdapter()
    return MockProvisioningAdapter()
