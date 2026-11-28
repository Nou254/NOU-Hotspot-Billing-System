"""Provider callbacks. The only unauthenticated write path in the product."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.services import payments

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/payment/callback", summary="Payment provider callback")
async def payment_callback(
    request: Request, context: TenantContext = Depends(tenant_context)
) -> dict[str, object]:
    body = await request.body()
    headers = {key.lower(): value for key, value in request.headers.items()}
    return await payments.handle_callback(
        context.session,
        tenant_id=context.tenant.id,
        headers=headers,
        body=body,
    )
