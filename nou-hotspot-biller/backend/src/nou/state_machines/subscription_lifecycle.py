"""Subscription lifecycle — one of the four independent machines.

Time moves a subscription forward (expiry, grace end, suspension end); money can
move it back (renewal). No payment state is referenced here: the payment machine
emits ``payment_verified``, and the subscription service decides that it means
``RENEW``. That decoupling is what lets a late payment revive a suspended
subscription without the payment machine knowing subscriptions exist.

| From | Event | To | Guards |
|---|---|---|---|
| pending_payment | ACTIVATE | active | payment_verified, router_acknowledged |
| pending_payment | ABANDON | ended | pending_window_elapsed |
| active | EXPIRE | grace | period_elapsed, grace_hours_configured |
| active | CANCEL_NOW | ended | cancellation_confirmed, no_refund_due |
| grace | RENEW | active | payment_verified, router_acknowledged |
| grace | GRACE_EXPIRE | suspended | grace_period_elapsed |
| suspended | RENEW | active | payment_verified, router_acknowledged |
| suspended | SUSPENSION_EXPIRE | ended | suspension_window_elapsed |
| suspended | CANCEL_NOW | ended | cancellation_confirmed |

Specification: Chapter 5 §5.3, Chapter 10 §10.2–10.5.
"""

from __future__ import annotations

from enum import StrEnum

from nou.state_machines.base import StateMachine, TransitionRule


class SubscriptionState(StrEnum):
    PENDING_PAYMENT = "pending_payment"
    ACTIVE = "active"
    GRACE = "grace"
    SUSPENDED = "suspended"
    ENDED = "ended"


class SubscriptionEvent(StrEnum):
    ACTIVATE = "ACTIVATE"
    EXPIRE = "EXPIRE"
    GRACE_EXPIRE = "GRACE_EXPIRE"
    SUSPENSION_EXPIRE = "SUSPENSION_EXPIRE"
    RENEW = "RENEW"
    CANCEL_NOW = "CANCEL_NOW"
    ABANDON = "ABANDON"


GUARD_PAYMENT_VERIFIED = "payment_verified"
GUARD_ROUTER_ACKNOWLEDGED = "router_acknowledged"
GUARD_PENDING_WINDOW_ELAPSED = "pending_window_elapsed"
GUARD_PERIOD_ELAPSED = "period_elapsed"
GUARD_GRACE_HOURS_CONFIGURED = "grace_hours_configured"
GUARD_GRACE_PERIOD_ELAPSED = "grace_period_elapsed"
GUARD_SUSPENSION_WINDOW_ELAPSED = "suspension_window_elapsed"
GUARD_CANCELLATION_CONFIRMED = "cancellation_confirmed"
GUARD_NO_REFUND_DUE = "no_refund_due"


class SubscriptionLifecycleMachine(StateMachine[SubscriptionState]):
    name = "subscription_lifecycle"
    initial = SubscriptionState.PENDING_PAYMENT
    terminal = frozenset({SubscriptionState.ENDED})
    rules = (
        TransitionRule(
            SubscriptionEvent.ACTIVATE.value,
            SubscriptionState.PENDING_PAYMENT,
            SubscriptionState.ACTIVE,
            (GUARD_PAYMENT_VERIFIED, GUARD_ROUTER_ACKNOWLEDGED),
        ),
        TransitionRule(
            SubscriptionEvent.ABANDON.value,
            SubscriptionState.PENDING_PAYMENT,
            SubscriptionState.ENDED,
            (GUARD_PENDING_WINDOW_ELAPSED,),
        ),
        TransitionRule(
            SubscriptionEvent.EXPIRE.value,
            SubscriptionState.ACTIVE,
            SubscriptionState.GRACE,
            (GUARD_PERIOD_ELAPSED, GUARD_GRACE_HOURS_CONFIGURED),
        ),
        TransitionRule(
            SubscriptionEvent.CANCEL_NOW.value,
            SubscriptionState.ACTIVE,
            SubscriptionState.ENDED,
            (GUARD_CANCELLATION_CONFIRMED, GUARD_NO_REFUND_DUE),
        ),
        TransitionRule(
            SubscriptionEvent.RENEW.value,
            SubscriptionState.GRACE,
            SubscriptionState.ACTIVE,
            (GUARD_PAYMENT_VERIFIED, GUARD_ROUTER_ACKNOWLEDGED),
        ),
        TransitionRule(
            SubscriptionEvent.GRACE_EXPIRE.value,
            SubscriptionState.GRACE,
            SubscriptionState.SUSPENDED,
            (GUARD_GRACE_PERIOD_ELAPSED,),
        ),
        TransitionRule(
            SubscriptionEvent.RENEW.value,
            SubscriptionState.SUSPENDED,
            SubscriptionState.ACTIVE,
            (GUARD_PAYMENT_VERIFIED, GUARD_ROUTER_ACKNOWLEDGED),
        ),
        TransitionRule(
            SubscriptionEvent.SUSPENSION_EXPIRE.value,
            SubscriptionState.SUSPENDED,
            SubscriptionState.ENDED,
            (GUARD_SUSPENSION_WINDOW_ELAPSED,),
        ),
        TransitionRule(
            SubscriptionEvent.CANCEL_NOW.value,
            SubscriptionState.SUSPENDED,
            SubscriptionState.ENDED,
            (GUARD_CANCELLATION_CONFIRMED,),
        ),
    )

    @property
    def allows_internet(self) -> bool:
        return self._state in {SubscriptionState.ACTIVE, SubscriptionState.GRACE}

    @property
    def requires_router_sync(self) -> bool:
        return self._state in {
            SubscriptionState.ACTIVE,
            SubscriptionState.SUSPENDED,
            SubscriptionState.ENDED,
        }
