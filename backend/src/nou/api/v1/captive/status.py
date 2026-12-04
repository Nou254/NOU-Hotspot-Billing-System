"""Captive portal API: everything the login page needs, unauthenticated."""


from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.utils.phone import normalise_phone

router = APIRouter(prefix="/captive", tags=["captive"])


class PaymentInitiate(BaseModel):
    msisdn: str
    package_version_id: uuid.UUID
    channel_id: uuid.UUID | None = None


class VoucherRedeem(BaseModel):
    msisdn: str
    code: str = Field(min_length=4, max_length=24)
    pin: str = Field(min_length=4, max_length=12)



@router.get("/status/{msisdn}", summary="Connection state for a number")


async def status(
    msisdn: str, context: TenantContext = Depends(tenant_context)
) -> dict[str, object]:
    phone = normalise_phone(msisdn)
    row = (
        await context.session.execute(
            text(
                """
                SELECT s.state, s.current_period_end, s.grace_ends_at,
                       p.name AS package_name, sub.id AS subscriber_id
                  FROM subscribers sub
                  JOIN subscriptions s ON s.subscriber_id = sub.id
                  JOIN package_versions v ON v.id = s.package_version_id
                  JOIN packages p ON p.id = v.package_id
                 WHERE sub.msisdn = :msisdn
                 ORDER BY s.created_at DESC LIMIT 1
                """
            ),
            {"msisdn": phone},
        )
    ).mappings().first()
    if row is None:
        return {"msisdn": phone, "state": "unknown"}
    return dict(row)
