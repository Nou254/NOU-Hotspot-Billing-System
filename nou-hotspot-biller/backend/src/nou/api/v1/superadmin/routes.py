"""N.O.U. staff API: tenants, plans, invoices, revenue, enforcement."""


from __future__ import annotations
from fastapi import APIRouter, Depends
from nou.api.deps.auth import NOU_ROLES, require_roles
from nou.api.v1.superadmin.audit import router as audit_router
from nou.api.v1.superadmin.dashboard import router as dashboard_router
from nou.api.v1.superadmin.enforcement import router as enforcement_router
from nou.api.v1.superadmin.invoice import router as invoice_router
from nou.api.v1.superadmin.plan import router as plan_router
from nou.api.v1.superadmin.revenue import router as revenue_router
from nou.api.v1.superadmin.tenant import router as tenant_router


router = APIRouter(
    prefix="/superadmin",
    tags=["superadmin"],
    dependencies=[Depends(require_roles(*NOU_ROLES))],
)


router.include_router(audit_router)


router.include_router(dashboard_router)


router.include_router(enforcement_router)


router.include_router(invoice_router)


router.include_router(plan_router)


router.include_router(revenue_router)


router.include_router(tenant_router)
