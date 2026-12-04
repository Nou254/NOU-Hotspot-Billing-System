"""Version 1 API router.

The route inventory follows Chapter 22 §22.3. Routers are mounted here only
after their contract exists, so ``/v1/openapi.json`` never advertises an
endpoint that cannot serve a request.
"""

from __future__ import annotations

from fastapi import APIRouter

from nou.api.v1.auth.routes import router as auth_router
from nou.api.v1.captive.routes import router as captive_router
from nou.api.v1.customer.routes import router as customer_router
from nou.api.v1.health import router as health_router
from nou.api.v1.isp.routes import router as isp_router
from nou.api.v1.public.routes import router as public_router
from nou.api.v1.superadmin.routes import router as superadmin_router
from nou.api.v1.webhooks.agent_sync import router as agent_sync_router
from nou.api.v1.webhooks.notification_receipt import router as receipt_router
from nou.api.v1.webhooks.payment_callback import router as webhooks_router

api_router = APIRouter(prefix="/v1")
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(public_router)
api_router.include_router(captive_router)
api_router.include_router(customer_router)
api_router.include_router(isp_router)
api_router.include_router(superadmin_router)
api_router.include_router(webhooks_router)
api_router.include_router(agent_sync_router)
api_router.include_router(receipt_router)
