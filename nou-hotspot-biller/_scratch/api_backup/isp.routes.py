"""ISP admin API used by the 38 isp-admin screens."""

from __future__ import annotations

import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import ISP_ROLES, require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.core.errors import ErrorCode, NouError
from nou.core.security.jwt import SessionClaims
from nou.services import lifecycle, reporting
from nou.services.provisioning import dispatch_queued
from nou.utils.phone import normalise_phone
from nou.utils.time import utc_now

router = APIRouter(
    prefix="/isp",
    tags=["isp"],
    dependencies=[Depends(require_roles(*ISP_ROLES))],
)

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


@router.get("/dashboard")
async def dashboard(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    counts = (
        await context.session.execute(
            text(
                "SELECT state, COUNT(*) AS count FROM subscriptions GROUP BY state"
            )
        )
    ).mappings().all()
    by_state = {row["state"]: int(row["count"]) for row in counts}
    revenue = (
        await context.session.execute(
            text(
                "SELECT COALESCE(SUM(amount_minor), 0) FROM payment_transactions "
                "WHERE status='succeeded' AND verified_at >= date_trunc('month', now())"
            )
        )
    ).scalar_one()
    routers = (
        await context.session.execute(
            text("SELECT status, COUNT(*) FROM routers GROUP BY status")
        )
    ).mappings().all()
    return {
        "tenant": context.tenant.subdomain,
        "subscriptions": {
            "active": by_state.get("active", 0),
            "grace": by_state.get("grace", 0),
            "suspended": by_state.get("suspended", 0),
            "pending": by_state.get("pending_payment", 0),
            "ended": by_state.get("ended", 0),
        },
        "revenue_this_month_minor": int(revenue),
        "routers": {row["status"]: int(row["count"]) for row in routers},
        "open_discrepancies": (
            await context.session.execute(
                text("SELECT COUNT(*) FROM reconciliation_discrepancies WHERE status='open'")
            )
        ).scalar_one(),
    }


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
        text(f"UPDATE subscribers SET {assignments}, updated_at = now() WHERE id = :id"),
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


@router.get("/packages")
async def packages(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT p.id, p.code, p.name, p.is_active, v.id AS version_id, "
                "v.price_minor, v.speed_down_kbps, v.device_limit, v.grace_hours "
                "FROM packages p LEFT JOIN package_versions v ON v.id = p.current_version_id "
                "ORDER BY p.name"
            )
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.get("/payments")
async def payments_list(
    limit: int = Query(default=50, ge=1, le=200),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT p.id, p.amount_minor, p.status, p.provider, p.provider_txn_id, "
                "p.phone, p.initiated_at, p.verified_at, sub.name AS subscriber_name "
                "FROM payment_transactions p JOIN subscribers sub ON sub.id = p.subscriber_id "
                "ORDER BY p.created_at DESC LIMIT :limit"
            ),
            {"limit": limit},
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.get("/at-risk")
async def at_risk(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    return {"items": await lifecycle.at_risk(context.session, days=7)}


@router.post("/at-risk/remind")
async def remind(context: TenantContext = Depends(tenant_context)) -> dict[str, int]:
    sent = await lifecycle.send_due_reminders(context.session, tenant_id=context.tenant.id)
    return {"sent": sent}


@router.post("/lifecycle/scan")
async def scan(context: TenantContext = Depends(tenant_context)) -> dict[str, int]:
    return await lifecycle.scan_tenant(context.session, tenant_id=context.tenant.id)


@router.get("/report/revenue")
async def revenue(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    start, end = reporting.period_bounds()
    return await reporting.revenue_summary(context.session, period_start=start, period_end=end)


@router.get("/report/trend")
async def trend(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    return {"items": await reporting.monthly_trend(context.session, months=6)}


@router.get("/reconciliation/discrepancies")
async def discrepancies(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    return {"items": await reporting.open_discrepancies(context.session)}


@router.get("/routers")
async def routers(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT r.id, r.name, r.serial_number, r.status, r.firmware_version, "
                "r.last_seen_at, s.name AS site_name FROM routers r "
                "LEFT JOIN sites s ON s.id = r.site_id ORDER BY r.name"
            )
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.post("/provisioning/dispatch")
async def dispatch(context: TenantContext = Depends(tenant_context)) -> dict[str, int]:
    return {"applied": await dispatch_queued(context.session, tenant_id=context.tenant.id)}


@router.get("/settings")
async def settings(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text("SELECT key, value, updated_at FROM tenant_settings ORDER BY key")
        )
    ).mappings().all()
    return {"items": {row["key"]: row["value"] for row in rows}}


@router.put("/settings")
async def update_setting(
    payload: SettingUpdate, context: TenantContext = Depends(tenant_context)
) -> dict[str, object]:
    import json

    await context.session.execute(
        text(
            "INSERT INTO tenant_settings (id, key, value, updated_by, created_at, updated_at) "
            "VALUES (:id, :key, CAST(:value AS jsonb), 'api', now(), now()) "
            "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_at = now()"
        ),
        {
            "id": str(uuid.uuid4()),
            "key": payload.key,
            "value": json.dumps(payload.value),
        },
    )
    return {"key": payload.key, "value": payload.value}


@router.get("/audit")
async def audit(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT id, user_id, action, entity_type, entity_id, created_at "
                "FROM user_audit_log ORDER BY created_at DESC LIMIT 100"
            )
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.get("/health")
async def tenant_health(context: TenantContext = Depends(tenant_context)) -> dict[str, object]:
    now = utc_now()
    return {
        "tenant": context.tenant.subdomain,
        "status": context.tenant.status,
        "server_time": now.isoformat(),
        "window": (now - timedelta(days=7)).isoformat(),
    }
