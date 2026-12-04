"""Payment lifecycle — one of the four independent machines.

Money is verified, never trusted from a browser redirect. ``VERIFY`` requires a
provider-confirmed transaction whose amount, account and currency match the
initiation exactly. A verified payment is immutable; corrections are new
ledger entries, never edits or deletes.

| From | Event | To | Guards |
|---|---|---|---|
| initiated | ACK | pending | provider_accepted |
| initiated | FAIL | failed | provider_rejected |
| initiated | EXPIRE | expired | timeout_elapsed |
| pending | VERIFY | verified | signature_valid, amount_matches, account_matches, not_duplicate |
| pending | FAIL | failed | provider_rejected |
| pending | EXPIRE | expired | timeout_elapsed |
| verified | REVERSE | reversed | chargeback_confirmed |

Specification: Chapter 5 §5.4, Chapter 9 §9.5–9.7, Chapter 13 §13.4.
"""

from __future__ import annotations

from enum import StrEnum

from nou.state_machines.base import StateMachine, TransitionRule


class PaymentState(StrEnum):
    INITIATED = "initiated"
    PENDING = "pending"
    VERIFIED = "verified"
    FAILED = "failed"
    EXPIRED = "expired"
    REVERSED = "reversed"


class PaymentEvent(StrEnum):
    ACK = "ACK"
    VERIFY = "VERIFY"
    FAIL = "FAIL"
    EXPIRE = "EXPIRE"
    REVERSE = "REVERSE"


GUARD_PROVIDER_ACCEPTED = "provider_accepted"
GUARD_PROVIDER_REJECTED = "provider_rejected"
GUARD_TIMEOUT_ELAPSED = "timeout_elapsed"
GUARD_SIGNATURE_VALID = "signature_valid"
GUARD_AMOUNT_MATCHES = "amount_matches"
GUARD_ACCOUNT_MATCHES = "account_matches"
GUARD_NOT_DUPLICATE = "not_duplicate"
GUARD_CHARGEBACK_CONFIRMED = "chargeback_confirmed"


class PaymentLifecycleMachine(StateMachine[PaymentState]):
    name = "payment_lifecycle"
    initial = PaymentState.INITIATED
    # ``verified`` is settled but not terminal: a confirmed chargeback may still
    # reverse it. Only the three absorbing outcomes are terminal.
    terminal = frozenset({PaymentState.FAILED, PaymentState.EXPIRED, PaymentState.REVERSED})
    rules = (
        TransitionRule(
            PaymentEvent.ACK.value,
            PaymentState.INITIATED,
            PaymentState.PENDING,
            (GUARD_PROVIDER_ACCEPTED,),
        ),
        TransitionRule(
            PaymentEvent.FAIL.value,
            PaymentState.INITIATED,
            PaymentState.FAILED,
            (GUARD_PROVIDER_REJECTED,),
        ),
        TransitionRule(
            PaymentEvent.EXPIRE.value,
            PaymentState.INITIATED,
            PaymentState.EXPIRED,
            (GUARD_TIMEOUT_ELAPSED,),
        ),
        TransitionRule(
            PaymentEvent.VERIFY.value,
            PaymentState.PENDING,
            PaymentState.VERIFIED,
            (
                GUARD_SIGNATURE_VALID,
                GUARD_AMOUNT_MATCHES,
                GUARD_ACCOUNT_MATCHES,
                GUARD_NOT_DUPLICATE,
            ),
        ),
        TransitionRule(
            PaymentEvent.FAIL.value,
            PaymentState.PENDING,
            PaymentState.FAILED,
            (GUARD_PROVIDER_REJECTED,),
        ),
        TransitionRule(
            PaymentEvent.EXPIRE.value,
            PaymentState.PENDING,
            PaymentState.EXPIRED,
            (GUARD_TIMEOUT_ELAPSED,),
        ),
        TransitionRule(
            PaymentEvent.REVERSE.value,
            PaymentState.VERIFIED,
            PaymentState.REVERSED,
            (GUARD_CHARGEBACK_CONFIRMED,),
        ),
    )

    @property
    def is_settled(self) -> bool:
        return self._state is PaymentState.VERIFIED

    @property
    def releases_subscription(self) -> bool:
        """Only ``verified`` may trigger activation; reversal is handled by reversal rows."""
        return self._state is PaymentState.VERIFIED
