"""Subscriber portal API. Every endpoint is scoped to the session's subscriber."""


from __future__ import annotations
from fastapi import APIRouter
from nou.api.v1.customer.device import router as device_router
from nou.api.v1.customer.me import router as me_router
from nou.api.v1.customer.payment import router as payment_router
from nou.api.v1.customer.renewal import router as renewal_router
from nou.api.v1.customer.subscription import router as subscription_router


router = APIRouter()


router.include_router(device_router)


router.include_router(me_router)


router.include_router(payment_router)


router.include_router(renewal_router)


router.include_router(subscription_router)
