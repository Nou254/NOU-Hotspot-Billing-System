"""Tenant and platform services: the superadmin side of the product.

Tenants, plans, platform invoices, the billing run, enforcement and the controls
that let NOU staff operate the platform without touching a tenant database.

Specification: Chapter 2–4.
"""

from __future__ import annotations

from nou.services.tenant import feature_flag, filing, subscriber_snapshot
from nou.services.tenant.adjustment import (
    create as create_adjustment,
    list_adjustments,
)
from nou.services.tenant.billing_run import (
    bill_tenant,
    close_period,
    open_period,
    periods,
    run as run_billing,
)
from nou.services.tenant.dispute import (
    is_open as dispute_open,
    list_disputes,
    open_dispute,
    resolve as resolve_dispute,
)
from nou.services.tenant.enforcement import (
    archive as archive_tenant,
    candidates as enforcement_candidates,
    restore as restore_tenant,
    run as run_enforcement,
    suspend as suspend_tenant,
)
from nou.services.tenant.impersonation import (
    active as active_impersonation,
    end as end_impersonation,
    expire_stale as expire_impersonations,
    list_sessions as impersonation_sessions,
    record_action as record_impersonation_action,
    start as start_impersonation,
)
from nou.services.tenant.invoice import (
    create as create_invoice,
    get as get_invoice,
    list_invoices,
    record_payment as record_invoice_payment,
    void as void_invoice,
)
from nou.services.tenant.onboarding import (
    by_subdomain,
    create as create_tenant,
    get as get_tenant,
    list_tenants,
    overview as tenant_overview,
    set_status as set_tenant_status,
    summary as tenant_summary,
)
from nou.services.tenant.plan_catalog import (
    create as create_plan,
    deactivate as deactivate_plan,
    get as get_plan,
    list_plans,
    monthly_charge,
)
from nou.services.tenant.provisioning import (
    activate as activate_tenant,
    pending as pending_tenants,
    schema_ready,
    status as provisioning_status,
)
from nou.services.tenant.subscriber_snapshot import (
    history as snapshot_history,
    latest as latest_snapshot,
    platform_totals,
    record as record_snapshot,
)

__all__ = [
    "activate_tenant",
    "active_impersonation",
    "archive_tenant",
    "bill_tenant",
    "by_subdomain",
    "close_period",
    "create_adjustment",
    "create_invoice",
    "create_plan",
    "create_tenant",
    "deactivate_plan",
    "dispute_open",
    "end_impersonation",
    "enforcement_candidates",
    "expire_impersonations",
    "feature_flag",
    "filing",
    "get_invoice",
    "get_plan",
    "get_tenant",
    "impersonation_sessions",
    "latest_snapshot",
    "list_adjustments",
    "list_disputes",
    "list_invoices",
    "list_plans",
    "list_tenants",
    "monthly_charge",
    "open_dispute",
    "open_period",
    "pending_tenants",
    "periods",
    "platform_totals",
    "provisioning_status",
    "record_impersonation_action",
    "record_invoice_payment",
    "record_snapshot",
    "resolve_dispute",
    "restore_tenant",
    "run_billing",
    "run_enforcement",
    "schema_ready",
    "set_tenant_status",
    "snapshot_history",
    "start_impersonation",
    "subscriber_snapshot",
    "suspend_tenant",
    "tenant_overview",
    "tenant_summary",
    "void_invoice",
]
