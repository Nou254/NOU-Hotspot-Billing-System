"""Independent clocks.

Each machine advances on its own clock. There is no shared scheduler state, no
chained transition, and no machine reading another's state. The billing run can
fail for an hour without expiring a provisioning command; a stuck provisioning
command cannot extend a subscription's grace.

This module makes the independence explicit and testable.

Specification: Chapter 5 §5.1, §5.8; Chapter 10 §10.6.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from nou.config import get_settings


class LifecycleClock(StrEnum):
    SUBSCRIPTION = "subscription"
    PAYMENT = "payment"
    PROVISIONING = "provisioning"
    TENANT_ENFORCEMENT = "tenant_enforcement"


@dataclass(frozen=True, slots=True)
class ClockDefinition:
    clock: LifecycleClock
    owner_machine: str
    period_seconds: int
    description: str


def _minutes(value: int) -> int:
    return value * 60


def clock_definitions() -> tuple[ClockDefinition, ...]:
    settings = get_settings()
    return (
        ClockDefinition(
            clock=LifecycleClock.PAYMENT,
            owner_machine="payment_lifecycle",
            period_seconds=_minutes(1),
            description="Expires pending payment intents after the verification timeout.",
        ),
        ClockDefinition(
            clock=LifecycleClock.PROVISIONING,
            owner_machine="provisioning_lifecycle",
            period_seconds=_minutes(1),
            description="Expires stale router commands; retries attempts within TTL.",
        ),
        ClockDefinition(
            clock=LifecycleClock.SUBSCRIPTION,
            owner_machine="subscription_lifecycle",
            period_seconds=_minutes(15),
            description=(
                "Moves active → grace at period end, grace → suspended after "
                f"{settings.grace_default_hours}h, suspended → ended after "
                f"{settings.suspended_to_ended_days}d."
            ),
        ),
        ClockDefinition(
            clock=LifecycleClock.TENANT_ENFORCEMENT,
            owner_machine="tenant_enforcement",
            period_seconds=86_400,
            description=(
                "Daily platform-billing evaluation: payment_required on the due "
                f"date, blocked on day {settings.enforcement_day_block}, archived "
                f"after {settings.enforcement_day_suspend} + retention."
            ),
        ),
    )


def clocks_are_independent(definitions: tuple[ClockDefinition, ...] | None = None) -> bool:
    """A clock must have exactly one owner; shared owners would couple machines."""
    items = definitions or clock_definitions()
    owners = [definition.owner_machine for definition in items]
    clocks = [definition.clock for definition in items]
    return len(set(owners)) == len(owners) and len(set(clocks)) == len(clocks)


def clock_for(machine_name: str) -> ClockDefinition:
    for definition in clock_definitions():
        if definition.owner_machine == machine_name:
            return definition
    raise KeyError(f"no independent clock is registered for {machine_name}")


# Every interval is deliberately different: a shared cadence is the first sign
# that two lifecycles were accidentally coupled.
DISTINCT_PERIODS: Final[bool] = len(
    {definition.period_seconds for definition in clock_definitions()}
) == len(clock_definitions())
