"""Provider adapters.

The domain depends only on the protocols in these modules. Local development
and tests use the in-process mocks; production refuses to start with a mock (see
``nou.main``). The real transports — aggregator (HMAC-signed), Daraja STK push,
Africa's Talking SMS, SES email, and the router agent over WireGuard — are
implemented in these modules and selected by ``.env``.

Specification: Chapter 11.
"""

from __future__ import annotations

from nou.adapters.notification import (
    AfricasTalkingSmsAdapter,
    DeliveryResult,
    MockNotificationAdapter,
    NotificationAdapter,
    NotificationAdapterError,
    NotificationChannel,
    NotificationMessage,
    SesEmailAdapter,
    build_notification_adapter,
)
from nou.adapters.payment import (
    AdapterError,
    AdapterUnavailable,
    AggregatorPaymentAdapter,
    CallbackEvent,
    CallbackVerificationError,
    DarajaPaymentAdapter,
    MockPaymentAdapter,
    PaymentAdapter,
    PaymentInitiationRequest,
    PaymentInitiationResult,
    PaymentStatus,
    build_payment_adapter,
)
from nou.adapters.provisioning import (
    AgentProvisioningAdapter,
    CommandOutcome,
    CommandResult,
    CommandType,
    MockProvisioningAdapter,
    ProvisioningAdapter,
    ProvisioningCommand,
    build_provisioning_adapter,
    new_command_id,
)
from nou.adapters.router import (
    AgentRouterTelemetryAdapter,
    MockRouterTelemetryAdapter,
    RouterSnapshot,
    RouterTelemetryAdapter,
    build_router_telemetry_adapter,
)

__all__ = [
    "AdapterError",
    "AdapterUnavailable",
    "AgentProvisioningAdapter",
    "AgentRouterTelemetryAdapter",
    "AggregatorPaymentAdapter",
    "AfricasTalkingSmsAdapter",
    "CallbackEvent",
    "CallbackVerificationError",
    "CommandOutcome",
    "CommandResult",
    "CommandType",
    "DarajaPaymentAdapter",
    "DeliveryResult",
    "MockNotificationAdapter",
    "MockPaymentAdapter",
    "MockProvisioningAdapter",
    "MockRouterTelemetryAdapter",
    "NotificationAdapter",
    "NotificationAdapterError",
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
    "SesEmailAdapter",
    "build_notification_adapter",
    "build_payment_adapter",
    "build_provisioning_adapter",
    "build_router_telemetry_adapter",
]
