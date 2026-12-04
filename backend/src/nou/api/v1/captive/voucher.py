"""Captive portal API: everything the login page needs, unauthenticated."""


from __future__ import annotations

import hashlib
import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.core.errors import ErrorCode, NouError
from nou.services.payments import activate_subscription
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



@router.post("/voucher/redeem", summary="Redeem a printed voucher")


async def redeem(
    payload: VoucherRedeem, context: TenantContext = Depends(tenant_context)
) -> dict[str, object]:
    phone = normalise_phone(payload.msisdn)
    voucher = (
        await context.session.execute(
            text(
                "SELECT v.*, b.package_version_id FROM vouchers v "
                "JOIN voucher_batches b ON b.id = v.batch_id "
                "WHERE upper(v.code) = upper(:code) FOR UPDATE"
            ),
            {"code": payload.code},
        )
    ).mappings().first()
    if voucher is None:
        raise NouError(ErrorCode.VOUCHER_INVALID)
    if voucher["status"] != "issued":
        raise NouError(ErrorCode.VOUCHER_ALREADY_USED)
    if str(voucher["pin_hash"]) != hashlib.sha256(payload.pin.encode()).hexdigest():
        raise NouError(ErrorCode.VOUCHER_INVALID, detail="Voucher PIN is incorrect.")

    subscriber_id = (
        await context.session.execute(
            text("SELECT id FROM subscribers WHERE msisdn = :msisdn"), {"msisdn": phone}
        )
    ).scalar_one_or_none()
    if subscriber_id is None:
        subscriber_id = uuid.uuid4()
        await context.session.execute(
            text(
                "INSERT INTO subscribers (id, msisdn, status, created_at, updated_at) "
                "VALUES (:id, :msisdn, 'active', now(), now())"
            ),
            {"id": str(subscriber_id), "msisdn": phone},
        )

    subscription_id = uuid.uuid4()
    await context.session.execute(
        text(
            "INSERT INTO subscriptions (id, subscriber_id, package_version_id, state, "
            "auto_renew, renewal_count, created_at, updated_at) "
            "VALUES (:id, :subscriber_id, :version_id, 'pending_payment', false, 0, now(), now())"
        ),
        {
            "id": str(subscription_id),
            "subscriber_id": str(subscriber_id),
            "version_id": str(voucher["package_version_id"]),
        },
    )
    await context.session.execute(
        text(
            "UPDATE vouchers SET status='redeemed', redeemed_by=:subscriber, "
            "redeemed_at=now(), updated_at=now() WHERE id=:id"
        ),
        {"id": str(voucher["id"]), "subscriber": str(subscriber_id)},
    )
    activation = await activate_subscription(
        context.session,
        tenant_id=context.tenant.id,
        subscription_id=subscription_id,
        package_version_id=uuid.UUID(str(voucher["package_version_id"])),
    )
    return {"redeemed": True, "subscription": activation}
