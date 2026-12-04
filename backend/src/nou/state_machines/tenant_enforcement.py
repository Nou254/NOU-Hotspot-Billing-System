"""Tenant enforcement machine — the platform-billing lock.

This machine never touches a subscriber. It answers one question for the
provisioning layer: may this tenant's routers receive new activations? Existing
subscribers keep their access while the ISP is in ``payment_required``; only a
``blocked`` tenant stops all provisioning.

Specification: Chapter 5 §5.6, Chapter 12 §12.7, Chapter 22 §22.9.3.
"""

from __future__ import annotations

from enum import StrEnum

from nou.state_machines.base import StateMachine, TransitionRule


class TenantState(StrEnum):
    PENDING_VERIFICATION = "pending_verification"
    TRIAL = "trial"
    ACTIVE = "active"
    PAYMENT_REQUIRED = "payment_required"
    BLOCKED = "blocked"
    ARCHIVED = "archived"


class TenantEvent(StrEnum):
    VERIFY = "VERIFY"
    START_TRIAL = "START_TRIAL"
    ACTIVATE = "ACTIVATE"
    PAYMENT_OVERDUE = "PAYMENT_OVERDUE"
    PAYMENT_RECEIVED = "PAYMENT_RECEIVED"
    ENFORCEMENT_BLOCK = "ENFORCEMENT_BLOCK"
    ARCHIVE = "ARCHIVE"


GUARD_KYC_APPROVED = "kyc_approved"
GUARD_FIRST_PAYMENT_VERIFIED = "first_payment_verified"
GUARD_INVOICE_OVERDUE = "invoice_overdue"
GUARD_PAYMENT_SETTLED = "payment_settled"
GUARD_DAY_THRESHOLD_REACHED = "day_threshold_reached"
GUARD_NO_OPEN_INVOICES = "no_open_invoices"
GUARD_RETENTION_ELAPSED = "retention_elapsed"


class TenantEnforcementMachine(StateMachine[TenantState]):
    name = "tenant_enforcement"
    initial = TenantState.PENDING_VERIFICATION
    terminal = frozenset({TenantState.ARCHIVED})
    rules = (
        TransitionRule(
            TenantEvent.VERIFY.value,
            TenantState.PENDING_VERIFICATION,
            TenantState.TRIAL,
            (GUARD_KYC_APPROVED,),
        ),
        TransitionRule(
            TenantEvent.ACTIVATE.value,
            TenantState.PENDING_VERIFICATION,
            TenantState.ACTIVE,
            (GUARD_KYC_APPROVED, GUARD_FIRST_PAYMENT_VERIFIED),
        ),
        TransitionRule(
            TenantEvent.ACTIVATE.value,
            TenantState.TRIAL,
            TenantState.ACTIVE,
            (GUARD_FIRST_PAYMENT_VERIFIED,),
        ),
        TransitionRule(
            TenantEvent.PAYMENT_OVERDUE.value,
            TenantState.ACTIVE,
            TenantState.PAYMENT_REQUIRED,
            (GUARD_INVOICE_OVERDUE,),
        ),
        TransitionRule(
            TenantEvent.PAYMENT_RECEIVED.value,
            TenantState.PAYMENT_REQUIRED,
            TenantState.ACTIVE,
            (GUARD_PAYMENT_SETTLED,),
        ),
        TransitionRule(
            TenantEvent.ENFORCEMENT_BLOCK.value,
            TenantState.PAYMENT_REQUIRED,
            TenantState.BLOCKED,
            (GUARD_DAY_THRESHOLD_REACHED, GUARD_INVOICE_OVERDUE),
        ),
        TransitionRule(
            TenantEvent.PAYMENT_RECEIVED.value,
            TenantState.BLOCKED,
            TenantState.ACTIVE,
            (GUARD_PAYMENT_SETTLED,),
        ),
        TransitionRule(
            TenantEvent.ARCHIVE.value,
            TenantState.BLOCKED,
            TenantState.ARCHIVED,
            (GUARD_NO_OPEN_INVOICES, GUARD_RETENTION_ELAPSED),
        ),
    )

    @property
    def blocks_new_provisioning(self) -> bool:
        """Blocked tenants cannot activate; payment_required may still renew.

        Renewals are allowed in ``payment_required`` so the ISP can trade out of
        arrears, but no new subscriber may be activated (Chapter 12 §12.7.2).
        """
        return self._state in {TenantState.BLOCKED, TenantState.ARCHIVED}

    @property
    def allows_new_activations(self) -> bool:
        return self._state in {TenantState.TRIAL, TenantState.ACTIVE}

    @property
    def is_read_only(self) -> bool:
        return self._state is TenantState.ARCHIVED
