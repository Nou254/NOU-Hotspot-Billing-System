"""Authentication endpoints for all three audiences."""


from __future__ import annotations

from fastapi import APIRouter

from nou.api.v1.auth.api_key import router as api_key_router
from nou.api.v1.auth.customer import router as customer_router
from nou.api.v1.auth.login import router as login_router
from nou.api.v1.auth.logout import router as logout_router
from nou.api.v1.auth.me import router as me_router
from nou.api.v1.auth.mfa import router as mfa_router
from nou.api.v1.auth.nou import router as nou_router
from nou.api.v1.auth.staff import router as staff_router
from nou.api.v1.auth.subscriber import router as subscriber_router

router = APIRouter()


router.include_router(api_key_router)
router.include_router(customer_router)
router.include_router(login_router)
router.include_router(logout_router)
router.include_router(me_router)
router.include_router(mfa_router)
router.include_router(nou_router)
router.include_router(staff_router)
router.include_router(subscriber_router)
