"""Authentication endpoints for all three audiences."""


from __future__ import annotations
from fastapi import APIRouter
from nou.api.v1.auth.customer import router as customer_router
from nou.api.v1.auth.login import router as login_router
from nou.api.v1.auth.logout import router as logout_router
from nou.api.v1.auth.me import router as me_router
from nou.api.v1.auth.nou import router as nou_router


router = APIRouter()


router.include_router(customer_router)


router.include_router(login_router)


router.include_router(logout_router)


router.include_router(me_router)


router.include_router(nou_router)
