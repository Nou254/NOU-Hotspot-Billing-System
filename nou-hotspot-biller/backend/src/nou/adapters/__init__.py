"""Provider adapters.

The domain depends only on the protocols in these modules. Local development
and tests use the mocks; production refuses to start with a mock (see
``nou.main``). Real provider clients land in Phase 1 behind the same protocols.

Specification: Chapter 11.
"""

from __future__ import annotations

from nou.adapters.notification import (
    DeliveryResult,
    MockNotificationAdapter,
    NotificationAdapter,
    NotificationChannel,
    NotificationMessage,
    build_notification_adapter,
)
from nou.adapters.payment import (
    AdapterError,
    CallbackEvent,
    CallbackVerificationError,
    MockPaymentAdapter,
    PaymentAdapter,
    PaymentInitiationRequest,
    PaymentInitiationResult,
    PaymentStatus,
    build_payment_adapter,
)
from nou.adapters.provisioning import (
    CommandOutcome,
    CommandResult,
    CommandType,
    MockProvisioningAdapter,
    ProvisioningAdapter,
    ProvisioningCommand,
    build_provisioning_adapter,
)
from nou.adapters.router import (
    MockRouterTelemetryAdapter,
    RouterSnapshot,
    RouterTelemetryAdapter,
    build_router_telemetry_adapter,
)

__all__ = [
    "AdapterError",
    "CallbackEvent",
    "CallbackVerificationError",
    "CommandOutcome",
    "CommandResult",
    "CommandType",
    "DeliveryResult",
    "MockNotificationAdapter",
    "MockPaymentAdapter",
    "MockProvisioningAdapter",
    "MockRouterTelemetryAdapter",
    "NotificationAdapter",
    "NotificationChannel",
    "NotificationMessage",
    "PaymentAdapter",
    "PaymentInitiationRequest",
    "PaymentInitiationResult",
    "PaymentStatus",
    "ProvisioningAdapter",
    "ProvisioningCommand",
    "RouterSnapshot",
    "RouterTelemetryAdapter",
    "build_notification_adapter",
    "build_payment_adapter",
    "build_provisioning_adapter",
    "build_router_telemetry_adapter",
]
