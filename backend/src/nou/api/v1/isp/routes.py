"""ISP admin API used by the 38 isp-admin screens."""


from __future__ import annotations

from fastapi import APIRouter, Depends

from nou.api.deps.auth import ISP_ROLES, require_roles
from nou.api.v1.isp.at_risk import router as at_risk_router
from nou.api.v1.isp.audit import router as audit_router
from nou.api.v1.isp.campaign import router as campaign_router
from nou.api.v1.isp.dashboard import router as dashboard_router
from nou.api.v1.isp.health import router as health_router
from nou.api.v1.isp.lifecycle import router as lifecycle_router
from nou.api.v1.isp.package import router as package_router
from nou.api.v1.isp.payment_channel import router as payment_channel_router
from nou.api.v1.isp.payments import router as payments_router
from nou.api.v1.isp.platform_billing import router as platform_billing_router
from nou.api.v1.isp.provisioning import router as provisioning_router
from nou.api.v1.isp.reconciliation import router as reconciliation_router
from nou.api.v1.isp.refund import router as refund_router
from nou.api.v1.isp.report import router as report_router
from nou.api.v1.isp.router import router as router_router
from nou.api.v1.isp.settings import router as settings_router
from nou.api.v1.isp.sms import router as sms_router
from nou.api.v1.isp.staff import router as staff_router
from nou.api.v1.isp.subscriber import router as subscriber_router
from nou.api.v1.isp.template import router as template_router
from nou.api.v1.isp.transaction import router as transaction_router
from nou.api.v1.isp.voucher import router as voucher_router
from nou.api.v1.isp.zone import router as zone_router

router = APIRouter(
    prefix="/isp",
    tags=["isp"],
    dependencies=[Depends(require_roles(*ISP_ROLES))],
)


router.include_router(at_risk_router)
router.include_router(audit_router)
router.include_router(campaign_router)
router.include_router(dashboard_router)
router.include_router(health_router)
router.include_router(lifecycle_router)
router.include_router(package_router)
router.include_router(payment_channel_router)
router.include_router(payments_router)
router.include_router(platform_billing_router)
router.include_router(provisioning_router)
router.include_router(reconciliation_router)
router.include_router(refund_router)
router.include_router(report_router)
router.include_router(router_router)
router.include_router(settings_router)
router.include_router(sms_router)
router.include_router(staff_router)
router.include_router(subscriber_router)
router.include_router(template_router)
router.include_router(transaction_router)
router.include_router(voucher_router)
router.include_router(zone_router)
