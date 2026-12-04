"""Bulk SMS campaigns for ISP marketing and service messages.

Dispatch is explicit and budget-aware; a campaign never sends just because it
was created.

Specification: Chapter 13 §13.6.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant
from nou.core.security.jwt import SessionClaims
from nou.services.notification import campaign as campaign_service

ISP_WRITE = require_roles("isp_owner", "isp_admin")
router = APIRouter(tags=["isp"])

SEGMENTS = ("all", "active", "grace", "suspended", "at_risk", "opted_in")


class CampaignCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    body: str = Field(min_length=3, max_length=1600)
    segment: str = "all"
    template_key: str = Field(default="campaign", max_length=80)
    scheduled_at: datetime | None = None


@router.get("/campaigns")
async def list_campaigns(
    limit: int = Query(50, ge=1, le=200),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    return {"items": await campaign_service.list_campaigns(context.session, limit=limit)}


@router.get("/campaigns/segments")
async def segments() -> dict[str, object]:
    return {"items": list(SEGMENTS)}


@router.post("/campaigns", status_code=201)
async def create_campaign(
    payload: CampaignCreate,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_WRITE),
) -> dict[str, object]:
    result = await campaign_service.create(
        context.session,
        name=payload.name,
        template_key=payload.template_key,
        body=payload.body,
        segment=payload.segment,
        scheduled_at=payload.scheduled_at,
        created_by=uuid.UUID(principal.subject)
        if principal.role != "api_key"
        else None,
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="campaign.created",
        entity_type="campaign",
        entity_id=str(result["id"]),
        after={"name": payload.name, "segment": payload.segment},
    )
    return result


@router.get("/campaigns/{campaign_id}")
async def campaign_detail(
    campaign_id: uuid.UUID,
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    return await campaign_service.get(context.session, campaign_id)


@router.post("/campaigns/{campaign_id}/dispatch")
async def dispatch_campaign(
    campaign_id: uuid.UUID,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_WRITE),
) -> dict[str, Any]:
    result = await campaign_service.dispatch(
        context.session,
        tenant_id=context.tenant.id,
        campaign_id=campaign_id,
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="campaign.dispatched",
        entity_type="campaign",
        entity_id=str(campaign_id),
        after=result,
    )
    return result


@router.post("/campaigns/{campaign_id}/cancel")
async def cancel_campaign(
    campaign_id: uuid.UUID,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_WRITE),
) -> dict[str, object]:
    result = await campaign_service.cancel(context.session, campaign_id=campaign_id)
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="campaign.cancelled",
        entity_type="campaign",
        entity_id=str(campaign_id),
    )
    return result
