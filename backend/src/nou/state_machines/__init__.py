"""The four independent state machines.

Importing this package registers nothing globally: machines are constructed per
entity by the service layer. The ``MACHINES`` map exists for schema generation,
documentation and the independence check.

Specification: Chapter 5.
"""

from __future__ import annotations

from nou.state_machines.base import (
    GuardFailed,
    StateMachine,
    TransitionError,
    TransitionResult,
    TransitionRule,
    assert_machines_are_independent,
)
from nou.state_machines.independent_clocks import (
    LifecycleClock,
    clock_definitions,
    clocks_are_independent,
)
from nou.state_machines.payment_lifecycle import (
    PaymentEvent,
    PaymentLifecycleMachine,
    PaymentState,
)
from nou.state_machines.provisioning_lifecycle import (
    ProvisioningEvent,
    ProvisioningLifecycleMachine,
    ProvisioningState,
)
from nou.state_machines.subscription_lifecycle import (
    SubscriptionEvent,
    SubscriptionLifecycleMachine,
    SubscriptionState,
)
from nou.state_machines.tenant_enforcement import (
    TenantEnforcementMachine,
    TenantEvent,
    TenantState,
)

MACHINES = {
    "subscription_lifecycle": SubscriptionLifecycleMachine,
    "payment_lifecycle": PaymentLifecycleMachine,
    "provisioning_lifecycle": ProvisioningLifecycleMachine,
    "tenant_enforcement": TenantEnforcementMachine,
}

__all__ = [
    "MACHINES",
    "GuardFailed",
    "LifecycleClock",
    "PaymentEvent",
    "PaymentLifecycleMachine",
    "PaymentState",
    "ProvisioningEvent",
    "ProvisioningLifecycleMachine",
    "ProvisioningState",
    "StateMachine",
    "SubscriptionEvent",
    "SubscriptionLifecycleMachine",
    "SubscriptionState",
    "TenantEnforcementMachine",
    "TenantEvent",
    "TenantState",
    "TransitionError",
    "TransitionResult",
    "TransitionRule",
    "assert_machines_are_independent",
    "clock_definitions",
    "clocks_are_independent",
]
