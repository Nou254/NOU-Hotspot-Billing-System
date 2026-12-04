"""Property tests: every state machine transition is total and audited.

The machines are pure and declared as data, so the suite can assert structural
invariants over all four without touching a database.

Specification: Chapter 26.
"""

from __future__ import annotations

from contextlib import suppress

import pytest
from hypothesis import given
from hypothesis import strategies as st

from nou.state_machines import (
    MACHINES,
    GuardFailed,
    PaymentEvent,
    PaymentLifecycleMachine,
    PaymentState,
    SubscriptionEvent,
    SubscriptionLifecycleMachine,
    SubscriptionState,
    TransitionError,
    assert_machines_are_independent,
    clock_definitions,
    clocks_are_independent,
)

pytestmark = pytest.mark.property


@pytest.mark.parametrize("machine_name", sorted(MACHINES))
def test_every_machine_has_an_initial_state(machine_name: str) -> None:
    machine = MACHINES[machine_name]()
    assert machine.state is machine.initial
    assert machine.allowed_events()


@pytest.mark.parametrize("machine_name", sorted(MACHINES))
def test_no_duplicate_transition_keys(machine_name: str) -> None:
    machine = MACHINES[machine_name]()
    keys = [(rule.source, rule.event) for rule in machine.rules]
    assert len(keys) == len(set(keys))


@pytest.mark.parametrize("machine_name", sorted(MACHINES))
def test_terminal_states_have_no_outgoing_events(machine_name: str) -> None:
    machine = MACHINES[machine_name]()
    for terminal in machine.terminal:
        assert machine.allowed_events(terminal) == ()


@pytest.mark.parametrize("machine_name", sorted(MACHINES))
def test_unknown_event_fails_closed(machine_name: str) -> None:
    machine = MACHINES[machine_name]()
    assert not machine.can("definitely-not-an-event")
    with pytest.raises(TransitionError):
        machine.fire("definitely-not-an-event")


def test_guarded_transition_requires_a_passing_guard() -> None:
    machine = SubscriptionLifecycleMachine(SubscriptionState.ACTIVE)
    guarded = next(
        rule
        for rule in SubscriptionLifecycleMachine.rules
        if rule.source is SubscriptionState.ACTIVE and rule.guards
    )
    with pytest.raises(GuardFailed):
        machine.fire(guarded.event)
    assert machine.state is SubscriptionState.ACTIVE


def test_transition_result_records_the_change() -> None:
    machine = PaymentLifecycleMachine(PaymentState.INITIATED)
    event = PaymentEvent.FAIL
    result = machine.fire(event.value, guard_results={"provider_rejected": True})
    assert result.from_state is PaymentState.INITIATED
    assert result.to_state is PaymentState.FAILED
    assert result.machine == machine.name
    assert result.event == event.value


@given(st.sampled_from(tuple(SubscriptionEvent)))
def test_every_event_is_total_or_raises(event: SubscriptionEvent) -> None:
    machine = SubscriptionLifecycleMachine()
    with suppress(TransitionError):
        machine.fire(event.value)
    assert machine.state in set(SubscriptionState)


def test_machines_are_independent() -> None:
    # The assertion helper raises if a state name leaks into another machine.
    assert_machines_are_independent(MACHINES)
    assert clocks_are_independent(clock_definitions())
