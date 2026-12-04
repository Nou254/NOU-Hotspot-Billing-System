"""N.O.U. staff API: tenants, plans, invoices, revenue, enforcement."""


from __future__ import annotations

from fastapi import APIRouter, Depends

from nou.api.deps.auth import NOU_ROLES, require_roles
from nou.api.v1.superadmin.adjustment import router as adjustment_router
from nou.api.v1.superadmin.audit import router as audit_router
from nou.api.v1.superadmin.dashboard import router as dashboard_router
from nou.api.v1.superadmin.dispute import router as dispute_router
from nou.api.v1.superadmin.enforcement import router as enforcement_router
from nou.api.v1.superadmin.feature_flag import router as feature_flag_router
from nou.api.v1.superadmin.filing import router as filing_router
from nou.api.v1.superadmin.infrastructure import router as infrastructure_router
from nou.api.v1.superadmin.invoice import router as invoice_router
from nou.api.v1.superadmin.plan import router as plan_router
from nou.api.v1.superadmin.revenue import router as revenue_router
from nou.api.v1.superadmin.settings import router as settings_router
from nou.api.v1.superadmin.tenant import router as tenant_router
from nou.api.v1.superadmin.token import router as token_router

router = APIRouter(
    prefix="/superadmin",
    tags=["superadmin"],
    dependencies=[Depends(require_roles(*NOU_ROLES))],
)


router.include_router(adjustment_router)
router.include_router(audit_router)
router.include_router(dashboard_router)
router.include_router(dispute_router)
router.include_router(enforcement_router)
router.include_router(feature_flag_router)
router.include_router(filing_router)
router.include_router(infrastructure_router)
router.include_router(invoice_router)
router.include_router(plan_router)
router.include_router(revenue_router)
router.include_router(settings_router)
router.include_router(tenant_router)
router.include_router(token_router)
