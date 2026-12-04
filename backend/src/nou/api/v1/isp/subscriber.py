"""ISP admin API used by the 38 isp-admin screens."""


from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.core.errors import ErrorCode, NouError
from nou.core.security.jwt import SessionClaims
from nou.utils.phone import normalise_phone

ISP_STAFF = require_roles("isp_owner", "isp_admin", "isp_staff")


class SubscriberCreate(BaseModel):
    msisdn: str
    name: str | None = None
    email: str | None = None
    zone_id: uuid.UUID | None = None


class SubscriberUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    status: str | None = Field(default=None, pattern="^(pending|active|suspended|terminated)$")
    notes: str | None = None


class SettingUpdate(BaseModel):
    key: str
    value: dict[str, object]


router = APIRouter()


@router.get("/subscribers")


async def list_subscribers(
    search: str | None = Query(default=None, max_length=80),
    state: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                """
                SELECT sub.id, sub.msisdn, sub.name, sub.status, sub.created_at,
                       s.state, s.current_period_end, p.name AS package_name,
                       COALESCE(pay.total_minor, 0) AS lifetime_minor
                  FROM subscribers sub
                  LEFT JOIN LATERAL (
                    SELECT * FROM subscriptions x WHERE x.subscriber_id = sub.id
                    ORDER BY x.created_at DESC LIMIT 1
                  ) s ON true
                  LEFT JOIN package_versions v ON v.id = s.package_version_id
                  LEFT JOIN packages p ON p.id = v.package_id
                  LEFT JOIN LATERAL (
                    SELECT SUM(amount_minor) AS total_minor FROM payment_transactions y
                    WHERE y.subscriber_id = sub.id AND y.status = 'succeeded'
                  ) pay ON true
                 WHERE (:search IS NULL OR sub.msisdn ILIKE '%' || :search || '%'
                        OR sub.name ILIKE '%' || :search || '%')
                   AND (:state IS NULL OR s.state = :state)
                 ORDER BY sub.created_at DESC LIMIT :limit
                """
            ),
            {"search": search, "state": state, "limit": limit},
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows], "count": len(rows)}


@router.post("/subscribers", status_code=201)


async def create_subscriber(
    payload: SubscriberCreate,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_STAFF),
) -> dict[str, object]:
    msisdn = normalise_phone(payload.msisdn)
    exists = (
        await context.session.execute(
            text("SELECT 1 FROM subscribers WHERE msisdn = :msisdn"), {"msisdn": msisdn}
        )
    ).scalar_one_or_none()
    if exists:
        raise NouError(ErrorCode.ALREADY_EXISTS, detail="That number is already registered.")
    subscriber_id = uuid.uuid4()
    await context.session.execute(
        text(
            "INSERT INTO subscribers (id, msisdn, name, email, status, zone_id, created_at, updated_at) "
            "VALUES (:id, :msisdn, :name, :email, 'pending', :zone, now(), now())"
        ),
        {
            "id": str(subscriber_id),
            "msisdn": msisdn,
            "name": payload.name,
            "email": payload.email,
            "zone": str(payload.zone_id) if payload.zone_id else None,
        },
    )
    await context.session.execute(
        text(
            "INSERT INTO user_audit_log (id, user_id, action, entity_type, entity_id, before, after, created_at) "
            "VALUES (:id, :user_id, 'subscriber.created', 'subscriber', :entity, '{}'::jsonb, "
            "CAST(:after AS jsonb), now())"
        ),
        {
            "id": str(uuid.uuid4()),
            "user_id": principal.subject,
            "entity": str(subscriber_id),
            "after": f'{{"msisdn": "{msisdn}"}}',
        },
    )
    return {"id": str(subscriber_id), "msisdn": msisdn, "status": "pending"}


@router.get("/subscribers/{subscriber_id}")


async def subscriber_detail(
    subscriber_id: uuid.UUID, context: TenantContext = Depends(tenant_context)
) -> dict[str, object]:
    row = (
        await context.session.execute(
            text(
                """
                SELECT sub.*, s.id AS subscription_id, s.state, s.current_period_start,
                       s.current_period_end, s.grace_ends_at, p.name AS package_name,
                       v.price_minor
                  FROM subscribers sub
                  LEFT JOIN LATERAL (
                    SELECT * FROM subscriptions x WHERE x.subscriber_id = sub.id
                    ORDER BY x.created_at DESC LIMIT 1
                  ) s ON true
                  LEFT JOIN package_versions v ON v.id = s.package_version_id
                  LEFT JOIN packages p ON p.id = v.package_id
                 WHERE sub.id = :id
                """
            ),
            {"id": str(subscriber_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="Subscriber not found.")
    return dict(row)


@router.patch("/subscribers/{subscriber_id}")


async def update_subscriber(
    subscriber_id: uuid.UUID,
    payload: SubscriberUpdate,
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    values = payload.model_dump(exclude_none=True)
    if not values:
        return {"updated": False}
    assignments = ", ".join(f"{key} = :{key}" for key in values)
    await context.session.execute(
        # Keys come from the update model, never from raw request strings.
        text(f"UPDATE subscribers SET {assignments}, updated_at = now() WHERE id = :id"),  # noqa: S608
        {**values, "id": str(subscriber_id)},
    )
    return {"updated": True, **values}


@router.get("/subscribers/{subscriber_id}/sessions")


async def subscriber_sessions(
    subscriber_id: uuid.UUID, context: TenantContext = Depends(tenant_context)
) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT id, ip_address, started_at, ended_at, bytes_in, bytes_out "
                "FROM sessions WHERE subscriber_id = :id ORDER BY started_at DESC LIMIT 50"
            ),
            {"id": str(subscriber_id)},
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}
