"""Captive portal API: everything the login page needs, unauthenticated."""


from __future__ import annotations

from fastapi import APIRouter

from nou.api.v1.captive.config import router as config_router
from nou.api.v1.captive.payment import router as payment_router
from nou.api.v1.captive.status import router as status_router
from nou.api.v1.captive.voucher import router as voucher_router

router = APIRouter()


router.include_router(config_router)


router.include_router(payment_router)


router.include_router(status_router)


router.include_router(voucher_router)
