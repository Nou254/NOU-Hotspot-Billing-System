"""Provisioning command lifecycle — one of the four independent machines.

A command is queued once, dispatched to exactly one router agent, acknowledged,
and then applied. Retries create attempts under the same command, not new
commands. Commands expire: an activation queued while a router was offline must
not execute days later and hand out free service.

| From | Event | To | Guards |
|---|---|---|---|
| queued | DISPATCH | dispatched | router_online, tenant_enforcement_allows |
| queued | EXPIRE | expired | ttl_elapsed |
| queued | SUPERSEDE | superseded | newer_command_exists |
| dispatched | ACK | acknowledged | agent_received, within_attempt_limit |
| dispatched | FAIL | failed | max_attempts_exceeded |
| dispatched | EXPIRE | expired | ttl_elapsed |
| acknowledged | APPLY | applied | router_applied, response_matches |
| acknowledged | FAIL | failed | router_rejected |

Specification: Chapter 5 §5.5, Chapter 12 §12.5, Chapter 13 §13.5.
"""

from __future__ import annotations

from enum import StrEnum

from nou.state_machines.base import StateMachine, TransitionRule


class ProvisioningState(StrEnum):
    QUEUED = "queued"
    DISPATCHED = "dispatched"
    ACKNOWLEDGED = "acknowledged"
    APPLIED = "applied"
    FAILED = "failed"
    EXPIRED = "expired"
    SUPERSEDED = "superseded"


class ProvisioningEvent(StrEnum):
    DISPATCH = "DISPATCH"
    ACK = "ACK"
    APPLY = "APPLY"
    FAIL = "FAIL"
    EXPIRE = "EXPIRE"
    SUPERSEDE = "SUPERSEDE"


GUARD_ROUTER_ONLINE = "router_online"
GUARD_TENANT_ENFORCEMENT_ALLOWS = "tenant_enforcement_allows"
GUARD_TTL_ELAPSED = "ttl_elapsed"
GUARD_NEWER_COMMAND_EXISTS = "newer_command_exists"
GUARD_AGENT_RECEIVED = "agent_received"
GUARD_WITHIN_ATTEMPT_LIMIT = "within_attempt_limit"
GUARD_MAX_ATTEMPTS_EXCEEDED = "max_attempts_exceeded"
GUARD_ROUTER_APPLIED = "router_applied"
GUARD_RESPONSE_MATCHES = "response_matches"
GUARD_ROUTER_REJECTED = "router_rejected"


class ProvisioningLifecycleMachine(StateMachine[ProvisioningState]):
    name = "provisioning_lifecycle"
    initial = ProvisioningState.QUEUED
    terminal = frozenset(
        {
            ProvisioningState.APPLIED,
            ProvisioningState.FAILED,
            ProvisioningState.EXPIRED,
            ProvisioningState.SUPERSEDED,
        }
    )
    rules = (
        TransitionRule(
            ProvisioningEvent.DISPATCH.value,
            ProvisioningState.QUEUED,
            ProvisioningState.DISPATCHED,
            (GUARD_ROUTER_ONLINE, GUARD_TENANT_ENFORCEMENT_ALLOWS),
        ),
        TransitionRule(
            ProvisioningEvent.EXPIRE.value,
            ProvisioningState.QUEUED,
            ProvisioningState.EXPIRED,
            (GUARD_TTL_ELAPSED,),
        ),
        TransitionRule(
            ProvisioningEvent.SUPERSEDE.value,
            ProvisioningState.QUEUED,
            ProvisioningState.SUPERSEDED,
            (GUARD_NEWER_COMMAND_EXISTS,),
        ),
        TransitionRule(
            ProvisioningEvent.ACK.value,
            ProvisioningState.DISPATCHED,
            ProvisioningState.ACKNOWLEDGED,
            (GUARD_AGENT_RECEIVED, GUARD_WITHIN_ATTEMPT_LIMIT),
        ),
        TransitionRule(
            ProvisioningEvent.FAIL.value,
            ProvisioningState.DISPATCHED,
            ProvisioningState.FAILED,
            (GUARD_MAX_ATTEMPTS_EXCEEDED,),
        ),
        TransitionRule(
            ProvisioningEvent.EXPIRE.value,
            ProvisioningState.DISPATCHED,
            ProvisioningState.EXPIRED,
            (GUARD_TTL_ELAPSED,),
        ),
        TransitionRule(
            ProvisioningEvent.APPLY.value,
            ProvisioningState.ACKNOWLEDGED,
            ProvisioningState.APPLIED,
            (GUARD_ROUTER_APPLIED, GUARD_RESPONSE_MATCHES),
        ),
        TransitionRule(
            ProvisioningEvent.FAIL.value,
            ProvisioningState.ACKNOWLEDGED,
            ProvisioningState.FAILED,
            (GUARD_ROUTER_REJECTED,),
        ),
    )

    @property
    def can_retry(self) -> bool:
        return self._state in {ProvisioningState.QUEUED, ProvisioningState.DISPATCHED}

    @property
    def is_successful(self) -> bool:
        return self._state is ProvisioningState.APPLIED
