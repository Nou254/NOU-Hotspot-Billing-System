"""Public (unauthenticated) endpoints: signup, catalogue, checkout.


These are the marketing site and the checkout page. They are tenant-scoped by


``?tenant=`` or ``X-Tenant-Slug``, except signup, which creates the tenant.


"""


from __future__ import annotations
from fastapi import APIRouter
from nou.api.v1.public.payment import router as payment_router
from nou.api.v1.public.plans import router as plans_router
from nou.api.v1.public.signup import router as signup_router
from nou.api.v1.public.tenants import router as tenants_router


router = APIRouter()


router.include_router(payment_router)


router.include_router(plans_router)


router.include_router(signup_router)


router.include_router(tenants_router)
