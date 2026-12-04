"""Public problem reports from the captive and marketing pages.

Reports are append-only audit records: they do not create a subscriber, do not
trigger a charge, and do not expose the reporters' identity to anyone but the
tenant's staff.

Specification: Chapter 17 §17.6, Chapter 18 §18.7.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant

router = APIRouter(prefix="/public", tags=["public"])


class ReportCreate(BaseModel):
    category: str = Field(default="connection", max_length=40)
    message: str = Field(min_length=5, max_length=4000)
    contact: str | None = Field(default=None, max_length=120)
    msisdn: str | None = Field(default=None, max_length=20)


@router.post("/report", status_code=201)
async def submit_report(
    payload: ReportCreate,
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    report_id = uuid.uuid4()
    await audit_tenant(
        context.session,
        user_id=None,
        action="public.report",
        entity_type="report",
        entity_id=str(report_id),
        after={
            "category": payload.category,
            "message": payload.message,
            "contact": payload.contact,
            "msisdn": payload.msisdn,
        },
    )
    return {"id": str(report_id), "status": "received"}
