"""Payment provider adapter contract and the local mock.

Every provider — aggregator, central Daraja, ISP Daraja — implements this
protocol. The domain never branches on a provider name; differences live behind
the adapter. Callback payloads are parsed and verified here, then handed to the
payment service as a normalised :class:`CallbackEvent`.

Specification: Chapter 11 §11.5, Chapter 13 §13.3–13.4.
"""

from __future__ import annotations

import json
import secrets
import time
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Final, Mapping, Protocol

from nou.config import PaymentAdapterName, get_settings


class AdapterError(Exception):
    """A provider call failed in a way the caller may retry."""


class AdapterUnavailable(AdapterError):
    """The provider is unreachable; the queue retries with backoff."""


class CallbackVerificationError(Exception):
    """Signature, timestamp or payload is not authentic. Never retriable."""


class PaymentStatus(StrEnum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    EXPIRED = "expired"


@dataclass(frozen=True, slots=True)
class PaymentInitiationRequest:
    tenant_id: str
    payment_id: str
    amount_minor: int
    phone: str
    account_reference: str
    description: str
    callback_url: str

    def __post_init__(self) -> None:
        if self.amount_minor <= 0:
            raise ValueError("amount_minor must be positive")
        if not self.phone.startswith("+254"):
            raise ValueError("phone must be a normalised Kenyan MSISDN")


@dataclass(frozen=True, slots=True)
class PaymentInitiationResult:
    provider: str
    provider_txn_id: str
    status: PaymentStatus
    checkout_url: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class CallbackEvent:
    provider: str
    provider_txn_id: str
    status: PaymentStatus
    amount_minor: int | None
    account_reference: str | None
    occurred_at_epoch: int
    raw: dict[str, Any] = field(default_factory=dict)


class PaymentAdapter(Protocol):
    name: str

    async def initiate(self, request: PaymentInitiationRequest) -> PaymentInitiationResult: ...

    async def query(self, provider_txn_id: str) -> PaymentInitiationResult: ...

    def parse_callback(
        self, headers: Mapping[str, str], body: bytes
    ) -> CallbackEvent: ...


class MockPaymentAdapter:
    """Deterministic local adapter.

    ``simulate`` is the test/dev entry point that produces the callback the real
    provider would send. It is never mounted in production.
    """

    name = "mock"

    def __init__(self) -> None:
        self.initiated: dict[str, PaymentInitiationResult] = {}
        self.callbacks: list[CallbackEvent] = []

    async def initiate(self, request: PaymentInitiationRequest) -> PaymentInitiationResult:
        provider_txn_id = f"MOCK-{secrets.token_hex(8).upper()}"
        result = PaymentInitiationResult(
            provider=self.name,
            provider_txn_id=provider_txn_id,
            status=PaymentStatus.PENDING,
            checkout_url=None,
            raw={"payment_id": request.payment_id, "amount": request.amount_minor},
        )
        self.initiated[provider_txn_id] = result
        return result

    async def query(self, provider_txn_id: str) -> PaymentInitiationResult:
        try:
            return self.initiated[provider_txn_id]
        except KeyError as exc:
            raise AdapterError(f"unknown mock transaction {provider_txn_id}") from exc

    def parse_callback(
        self, headers: Mapping[str, str], body: bytes
    ) -> CallbackEvent:
        try:
            payload = json.loads(body)
            status = PaymentStatus(payload["status"])
            provider_txn_id = str(payload["provider_txn_id"])
        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            raise CallbackVerificationError("malformed mock callback") from exc

        event = CallbackEvent(
            provider=self.name,
            provider_txn_id=provider_txn_id,
            status=status,
            amount_minor=int(payload["amount_minor"]) if "amount_minor" in payload else None,
            account_reference=payload.get("account_reference"),
            occurred_at_epoch=int(payload.get("occurred_at", time.time())),
            raw=payload,
        )
        self.callbacks.append(event)
        return event

    def simulate(
        self,
        *,
        provider_txn_id: str,
        status: PaymentStatus = PaymentStatus.SUCCEEDED,
        amount_minor: int | None = None,
        account_reference: str | None = None,
    ) -> CallbackEvent:
        return self.parse_callback(
            {},
            json.dumps(
                {
                    "provider_txn_id": provider_txn_id,
                    "status": status.value,
                    "amount_minor": amount_minor,
                    "account_reference": account_reference,
                    "occurred_at": int(time.time()),
                }
            ).encode(),
        )


_PENDING_MESSAGE: Final = (
    "provider adapter is implemented in Phase 1; the mock adapter is the only "
    "one wired in the scaffold"
)


class PendingProviderAdapter:
    """Explicit placeholder: fails loudly instead of pretending to charge."""

    def __init__(self, name: str) -> None:
        self.name = name

    async def initiate(self, request: PaymentInitiationRequest) -> PaymentInitiationResult:
        raise NotImplementedError(_PENDING_MESSAGE)

    async def query(self, provider_txn_id: str) -> PaymentInitiationResult:
        raise NotImplementedError(_PENDING_MESSAGE)

    def parse_callback(self, headers: Mapping[str, str], body: bytes) -> CallbackEvent:
        raise NotImplementedError(_PENDING_MESSAGE)


def build_payment_adapter() -> PaymentAdapter:
    settings = get_settings()
    name = settings.payment_adapter
    if name is PaymentAdapterName.MOCK:
        if settings.is_production:
            raise RuntimeError("mock payment adapter cannot run in production")
        return MockPaymentAdapter()
    return PendingProviderAdapter(name.value)
