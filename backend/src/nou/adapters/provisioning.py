"""Router command adapter contract and the local mock.

The API never talks to a router directly. It writes a command row, enqueues the
command id, and the worker dispatches through this adapter to the tenant's router
agent over the WireGuard tunnel. ``command_id`` is the agent's idempotency key.

Specification: Chapter 11 §11.4, Chapter 12 §12.5–12.6.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol

import httpx

from nou.config import get_settings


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


class AgentProvisioningAdapter:
    """Dispatch commands to the router agent over the WireGuard tunnel.

    ``POST {agent_base_url}/v1/commands`` with the command as JSON and an
    ``X-Agent-Signature`` HMAC-SHA256 over the raw body. ``command_id`` is the
    agent's idempotency key (``X-Idempotency-Key``), so a retried dispatch is
    applied once (Chapter 12 §12.5–12.6).
    """

    name = "agent"

    def __init__(self, *, base_url: str, shared_secret: str | None) -> None:
        self.base_url = base_url.rstrip("/")
        self.shared_secret = shared_secret or ""

    def _sign(self, body: bytes) -> str:
        return hmac.new(self.shared_secret.encode(), body, hashlib.sha256).hexdigest()

    async def dispatch(self, command: ProvisioningCommand) -> CommandResult:
        if command.is_expired():
            return CommandResult(
                command_id=command.command_id,
                outcome=CommandOutcome.EXPIRED,
                applied_at_epoch=None,
                detail="command TTL elapsed before dispatch",
            )
        body = json.dumps(
            {
                "command_id": command.command_id,
                "router_id": command.router_id,
                "type": command.command_type.value,
                "payload": command.payload,
                "expires_at": command.expires_at_epoch,
                "attempt": command.attempt,
            },
            separators=(",", ":"),
            sort_keys=True,
        ).encode()
        headers = {
            "Content-Type": "application/json",
            "X-Idempotency-Key": command.idempotency_key(),
            "X-Agent-Signature": self._sign(body),
        }
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/v1/commands", content=body, headers=headers
                )
            except httpx.HTTPError as exc:
                return CommandResult(
                    command_id=command.command_id,
                    outcome=CommandOutcome.FAILED,
                    applied_at_epoch=None,
                    detail=f"agent unreachable: {exc}",
                )
        if response.status_code >= 400:
            return CommandResult(
                command_id=command.command_id,
                outcome=CommandOutcome.FAILED,
                applied_at_epoch=None,
                detail=f"agent returned {response.status_code}: {response.text[:200]}",
            )
        payload = response.json() if response.content else {}
        applied = bool(payload.get("applied", True))
        return CommandResult(
            command_id=command.command_id,
            outcome=CommandOutcome.APPLIED if applied else CommandOutcome.DISPATCHED,
            applied_at_epoch=int(time.time()) if applied else None,
            detail=payload.get("detail"),
            router_response=payload,
        )

    async def health(self, tenant_id: str, router_id: str) -> bool:
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/v1/health",
                    params={"router_id": router_id},
                    headers={"X-Agent-Signature": self._sign(router_id.encode())},
                )
            except httpx.HTTPError:
                return False
        return response.status_code < 400


def new_command_id() -> str:
    return f"cmd_{secrets.token_hex(12)}"


def build_provisioning_adapter() -> ProvisioningAdapter:
    """Select the router-command transport.

    When ``AGENT_BASE_URL`` is configured the real agent transport is used in
    every environment. Without it, production fails closed and local/dev use the
    in-process mock.
    """
    settings = get_settings()
    if settings.agent_base_url:
        return AgentProvisioningAdapter(
            base_url=settings.agent_base_url,
            shared_secret=settings.agent_shared_secret or settings.enrollment_hmac_key,
        )
    if settings.is_production:
        raise RuntimeError("AGENT_BASE_URL must be configured in production")
    return MockProvisioningAdapter()
