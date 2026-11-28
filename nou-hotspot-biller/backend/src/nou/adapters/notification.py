"""SMS and email adapter contract and the local mock.

Notifications are never on the money path: a failed SMS must not roll back a
verified payment. The outbox pattern records the intent in the database and the
worker retries. The mock keeps an in-memory outbox so tests can assert the exact
message a subscriber would receive.

Specification: Chapter 14 §14.4, Chapter 23 §23.8.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol

from nou.config import NotificationAdapterName, get_settings


class NotificationChannel(StrEnum):
    SMS = "sms"
    EMAIL = "email"


class DeliveryStatus(StrEnum):
    QUEUED = "queued"
    SENT = "sent"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class NotificationMessage:
    channel: NotificationChannel
    recipient: str
    subject: str | None
    body: str
    template_key: str | None = None
    tenant_id: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class DeliveryResult:
    provider: str
    provider_message_id: str
    status: DeliveryStatus
    sent_at_epoch: int


class NotificationAdapter(Protocol):
    name: str

    async def send(self, message: NotificationMessage) -> DeliveryResult: ...


class MockNotificationAdapter:
    name = "mock"

    def __init__(self) -> None:
        self.outbox: list[tuple[NotificationMessage, DeliveryResult]] = []

    async def send(self, message: NotificationMessage) -> DeliveryResult:
        result = DeliveryResult(
            provider=self.name,
            provider_message_id=f"mock-{len(self.outbox) + 1}",
            status=DeliveryStatus.SENT,
            sent_at_epoch=int(time.time()),
        )
        self.outbox.append((message, result))
        return result

    def last_message_to(self, recipient: str) -> NotificationMessage | None:
        for message, _result in reversed(self.outbox):
            if message.recipient == recipient:
                return message
        return None


class PendingNotificationAdapter:
    def __init__(self, name: str) -> None:
        self.name = name

    async def send(self, message: NotificationMessage) -> DeliveryResult:
        raise NotImplementedError(
            "notification provider is implemented in Phase 1; use the mock adapter"
        )


def build_notification_adapter() -> NotificationAdapter:
    settings = get_settings()
    name = settings.notification_adapter
    if name is NotificationAdapterName.MOCK:
        if settings.is_production:
            raise RuntimeError("mock notification adapter cannot run in production")
        return MockNotificationAdapter()
    return PendingNotificationAdapter(name.value)
