"""Tenant and platform services: the superadmin side of the product.

Tenants, plans, platform invoices, the billing run, enforcement and the controls
that let NOU staff operate the platform without touching a tenant database.

Specification: Chapter 2–4.
"""

from __future__ import annotations

from nou.services.tenant import feature_flag, filing, subscriber_snapshot
from nou.services.tenant.adjustment import (
    create as create_adjustment,
)
from nou.services.tenant.adjustment import (
    list_adjustments,
)
from nou.services.tenant.billing_run import (
    bill_tenant,
    close_period,
    open_period,
    periods,
)
from nou.services.tenant.billing_run import (
    run as run_billing,
)
from nou.services.tenant.dispute import (
    is_open as dispute_open,
)
from nou.services.tenant.dispute import (
    list_disputes,
    open_dispute,
)
from nou.services.tenant.dispute import (
    resolve as resolve_dispute,
)
from nou.services.tenant.enforcement import (
    archive as archive_tenant,
)
from nou.services.tenant.enforcement import (
    candidates as enforcement_candidates,
)
from nou.services.tenant.enforcement import (
    restore as restore_tenant,
)
from nou.services.tenant.enforcement import (
    run as run_enforcement,
)
from nou.services.tenant.enforcement import (
    suspend as suspend_tenant,
)
from nou.services.tenant.impersonation import (
    active as active_impersonation,
)
from nou.services.tenant.impersonation import (
    end as end_impersonation,
)
from nou.services.tenant.impersonation import (
    expire_stale as expire_impersonations,
)
from nou.services.tenant.impersonation import (
    list_sessions as impersonation_sessions,
)
from nou.services.tenant.impersonation import (
    record_action as record_impersonation_action,
)
from nou.services.tenant.impersonation import (
    start as start_impersonation,
)
from nou.services.tenant.invoice import (
    create as create_invoice,
)
from nou.services.tenant.invoice import (
    get as get_invoice,
)
from nou.services.tenant.invoice import (
    list_invoices,
)
from nou.services.tenant.invoice import (
    record_payment as record_invoice_payment,
)
from nou.services.tenant.invoice import (
    void as void_invoice,
)
from nou.services.tenant.onboarding import (
    by_subdomain,
    list_tenants,
)
from nou.services.tenant.onboarding import (
    create as create_tenant,
)
from nou.services.tenant.onboarding import (
    get as get_tenant,
)
from nou.services.tenant.onboarding import (
    overview as tenant_overview,
)
from nou.services.tenant.onboarding import (
    set_status as set_tenant_status,
)
from nou.services.tenant.onboarding import (
    summary as tenant_summary,
)
from nou.services.tenant.plan_catalog import (
    create as create_plan,
)
from nou.services.tenant.plan_catalog import (
    deactivate as deactivate_plan,
)
from nou.services.tenant.plan_catalog import (
    get as get_plan,
)
from nou.services.tenant.plan_catalog import (
    list_plans,
    monthly_charge,
)
from nou.services.tenant.provisioning import (
    activate as activate_tenant,
)
from nou.services.tenant.provisioning import (
    pending as pending_tenants,
)
from nou.services.tenant.provisioning import (
    schema_ready,
)
from nou.services.tenant.provisioning import (
    status as provisioning_status,
)
from nou.services.tenant.subscriber_snapshot import (
    history as snapshot_history,
)
from nou.services.tenant.subscriber_snapshot import (
    latest as latest_snapshot,
)
from nou.services.tenant.subscriber_snapshot import (
    platform_totals,
)
from nou.services.tenant.subscriber_snapshot import (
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
