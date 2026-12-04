"""Generic, pure state machine.

A machine is a table of ``(source, event) → target`` rules plus named guards.
Nothing here talks to a database, a clock, or another machine. Firing a
transition returns a record that the service persists in the same transaction
as the entity update.

Guards fail closed: a guard that is not explicitly reported as passing blocks
the transition.

Specification: Chapter 5 §5.2–5.5.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Generic, Mapping, TypeVar

S = TypeVar("S", bound=StrEnum)


class TransitionError(Exception):
    """The requested event is not legal from the current state."""

    def __init__(self, machine: str, state: str, event: str) -> None:
        self.machine = machine
        self.state = state
        self.event = event
        super().__init__(f"{machine}: event {event!r} is not legal from {state!r}")


class GuardFailed(TransitionError):
    """The transition exists but a guard refused it."""

    def __init__(self, machine: str, state: str, event: str, failed: tuple[str, ...]) -> None:
        self.failed_guards = failed
        super().__init__(machine, state, event)
        self.args = (
            f"{machine}: guards failed for {event!r} from {state!r}: {', '.join(failed)}",
        )


@dataclass(frozen=True, slots=True)
class TransitionRule(Generic[S]):
    event: str
    source: S
    target: S
    guards: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class TransitionResult(Generic[S]):
    machine: str
    event: str
    from_state: S
    to_state: S
    occurred_at: datetime
    guard_results: Mapping[str, bool] = field(default_factory=dict)
    reason: str | None = None


class StateMachine(Generic[S]):
    """Subclass and declare ``name``, ``initial`` and ``rules``."""

    name: str = "state_machine"
    initial: S
    rules: tuple[TransitionRule[S], ...] = ()
    terminal: frozenset[S] = frozenset()

    def __init__(self, state: S | None = None) -> None:
        self._state: S = state or self.initial
        self._validate()

    # --- introspection -------------------------------------------------
    @property
    def state(self) -> S:
        return self._state

    @property
    def is_terminal(self) -> bool:
        return self._state in self.terminal

    def allowed_events(self, state: S | None = None) -> tuple[str, ...]:
        current = state or self._state
        return tuple(rule.event for rule in self.rules if rule.source is current)

    def can(self, event: str, *, guard_results: Mapping[str, bool] | None = None) -> bool:
        try:
            self._resolve(event, guard_results)
        except TransitionError:
            return False
        return True

    def target_for(self, event: str) -> S:
        return self._resolve(event, None)[0].target

    # --- mutation ------------------------------------------------------
    def fire(
        self,
        event: str,
        *,
        guard_results: Mapping[str, bool] | None = None,
        reason: str | None = None,
    ) -> TransitionResult[S]:
        rule, failed = self._resolve(event, guard_results)
        if failed:
            raise GuardFailed(self.name, self._state.value, event, failed)
        previous = self._state
        self._state = rule.target
        return TransitionResult(
            machine=self.name,
            event=event,
            from_state=previous,
            to_state=rule.target,
            occurred_at=datetime.now(UTC),
            guard_results=dict(guard_results or {}),
            reason=reason,
        )

    def reset(self, state: S | None = None) -> None:
        """Test/admin helper; production code constructs a new machine."""
        self._state = state or self.initial

    # --- internals -----------------------------------------------------
    def _resolve(
        self, event: str, guard_results: Mapping[str, bool] | None
    ) -> tuple[TransitionRule[S], tuple[str, ...]]:
        matching = [
            rule
            for rule in self.rules
            if rule.source is self._state and rule.event == event
        ]
        if not matching:
            raise TransitionError(self.name, self._state.value, event)
        rule = matching[0]
        results = guard_results or {}
        failed = tuple(guard for guard in rule.guards if not results.get(guard, False))
        return rule, failed

    def _validate(self) -> None:
        seen: set[tuple[S, str]] = set()
        for rule in self.rules:
            key = (rule.source, rule.event)
            if key in seen:
                raise ValueError(f"{self.name}: duplicate rule for {key}")
            seen.add(key)
            if not rule.event.isupper():
                raise ValueError(f"{self.name}: event names must be upper snake case")
            if rule.source is rule.target:
                raise ValueError(f"{self.name}: self-transitions are not modelled")


def assert_machines_are_independent(
    machines: Mapping[str, type[StateMachine]],
) -> None:
    """Fail if any machine's rule table names another machine's state.

    Independence is structural, not a convention: a subscription state value
    must never appear in the payment table (Chapter 5 §5.1).
    """
    state_owners: dict[tuple[type[object], str], str] = {}
    for name, machine in machines.items():
        state_type = machine.initial.__class__
        for state in state_type:
            key = (state_type, state.value)
            owner = state_owners.get(key)
            if owner is not None and owner != name:
                raise ValueError(
                    f"state {state.value!r} is shared by {owner} and {name}"
                )
            state_owners[key] = name
            state_owners[state.value] = name
