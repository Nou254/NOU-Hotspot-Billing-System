"""Platform infrastructure status.

These are operational read-outs, never secrets: whether a provider is configured,
how many routers the platform knows about, and which agents are waiting to enrol.

Specification: Chapter 24 §24.4, Chapter 25 §25.3.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query
from sqlalchemy import text

from nou.config import get_settings
from nou.core.database import get_session_factory
from nou.core.tenant_session import tenant_session

router = APIRouter(prefix="/infrastructure", tags=["superadmin"])


@router.get("/summary")
async def summary() -> dict[str, object]:
    settings = get_settings()
    async with get_session_factory()() as session:
        tenants = int(
            (await session.execute(text("SELECT COUNT(*) FROM public.tenants"))).scalar_one()
        )
        pending_tokens = int(
            (
                await session.execute(
                    text(
                        "SELECT COUNT(*) FROM public.enrollment_tokens "
                        "WHERE used_at IS NULL AND expires_at > now()"
                    )
                )
            ).scalar_one()
        )
    return {
        "environment": settings.environment.value,
        "tenants": tenants,
        "pending_enrollment_tokens": pending_tokens,
        "payment_adapter": settings.payment_adapter.value,
        "notification_adapter": settings.notification_adapter.value,
        "agent_configured": bool(settings.agent_base_url),
        "wireguard_endpoint": settings.wireguard_endpoint,
        "secrets_backend": settings.secrets_backend,
    }


@router.get("/agents")
async def agents() -> dict[str, object]:
    settings = get_settings()
    async with get_session_factory()() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT e.id, e.tenant_id, t.subdomain, e.router_serial, e.expires_at, "
                    "e.used_at FROM public.enrollment_tokens e "
                    "JOIN public.tenants t ON t.id = e.tenant_id "
                    "WHERE e.used_at IS NULL AND e.expires_at > now() "
                    "ORDER BY e.created_at DESC LIMIT 100"
                )
            )
        ).mappings().all()
    return {
        "agent_base_url": settings.agent_base_url,
        "configured": bool(settings.agent_base_url),
        "pending": [dict(row) for row in rows],
    }


@router.get("/payments")
async def payments() -> dict[str, object]:
    settings = get_settings()
    return {
        "adapter": settings.payment_adapter.value,
        "aggregator_configured": bool(
            settings.aggregator_api_key and settings.aggregator_merchant_id
        ),
        "daraja_configured": bool(
            settings.daraja_consumer_key and settings.daraja_passkey
        ),
        "callback_tolerance_seconds": settings.payment_callback_tolerance_seconds,
    }


@router.get("/sms")
async def sms() -> dict[str, object]:
    settings = get_settings()
    return {
        "adapter": settings.notification_adapter.value,
        "africastalking_configured": bool(settings.africastalking_api_key),
        "ses_configured": bool(settings.aws_access_key_id and settings.aws_secret_access_key),
        "unknown_delivery_timeout_hours": settings.sms_delivery_unknown_timeout_hours,
    }


@router.get("/routers")
async def routers(limit: int = Query(50, ge=1, le=200)) -> dict[str, object]:
    async with get_session_factory()() as session:
        tenants = (
            await session.execute(
                text(
                    "SELECT id, subdomain FROM public.tenants "
                    "WHERE status IN ('active','provisioning_blocked') "
                    "ORDER BY created_at LIMIT :limit"
                ),
                {"limit": limit},
            )
        ).mappings().all()
    items: list[dict[str, object]] = []
    totals = {"routers": 0, "online": 0, "offline": 0, "pending": 0}
    for tenant in tenants:
        tenant_id = uuid.UUID(str(tenant["id"]))
        try:
            async with tenant_session(tenant_id) as session:
                rows = (
                    await session.execute(
                        text("SELECT status, COUNT(*) AS count FROM routers GROUP BY status")
                    )
                ).mappings().all()
                counts = {str(row["status"]): int(row["count"]) for row in rows}
        except Exception:  # a tenant with an unready schema must not break the page
            counts = {}
        totals["routers"] += sum(counts.values())
        totals["online"] += counts.get("online", 0)
        totals["offline"] += counts.get("offline", 0)
        totals["pending"] += counts.get("pending", 0)
        items.append({"tenant": tenant["subdomain"], "routers": counts})
    return {"items": items, "totals": totals}


@router.get("/radius")
async def radius() -> dict[str, object]:
    async with get_session_factory()() as session:
        row = (
            await session.execute(
                text("SELECT value FROM public.global_settings WHERE key = 'radius'")
            )
        ).scalar_one_or_none()
    if row is None:
        return {"configured": False, "mode": "hotspot-local"}
    return {"configured": True, "settings": row}
