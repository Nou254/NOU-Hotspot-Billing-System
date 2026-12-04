"""Notification templates owned by the tenant.

A template is a versioned row, not code. Saving a new body creates the next
version so a send already in flight keeps the wording it was rendered with.

Specification: Chapter 13 §13.3.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant
from nou.core.security.jwt import SessionClaims
from nou.services.notification import template as template_service

ISP_WRITE = require_roles("isp_owner", "isp_admin")
router = APIRouter(prefix="/templates", tags=["isp"])


class TemplateUpsert(BaseModel):
    key: str = Field(min_length=2, max_length=80)
    channel: str = Field(default="sms", pattern="^(sms|email)$")
    body: str = Field(min_length=1, max_length=4000)
    subject: str | None = Field(default=None, max_length=160)
    locale: str = Field(default="en-KE", max_length=10)


@router.get("")
async def list_templates(
    channel: str | None = Query(default=None),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    return {"items": await template_service.list_templates(context.session, channel=channel)}


@router.put("")
async def upsert_template(
    payload: TemplateUpsert,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_WRITE),
) -> dict[str, object]:
    result = await template_service.upsert(
        context.session,
        key=payload.key,
        channel=payload.channel,
        body=payload.body,
        subject=payload.subject,
        locale=payload.locale,
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="template.updated",
        entity_type="notification_template",
        entity_id=str(result["id"]),
        after={"key": payload.key, "version": result["version"]},
    )
    return result


@router.post("/seed")
async def seed_templates(
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_WRITE),
) -> dict[str, object]:
    created = await template_service.seed_defaults(context.session)
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="template.seeded",
        entity_type="notification_template",
        entity_id=None,
        after={"created": created},
    )
    return {"created": created}
