"""Zones and sites: where routers physically live.

A router belongs to one site; sites group into zones for reporting. Moving a
router is the only way coverage changes.

Specification: Chapter 7 §7.2.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.core.security.jwt import SessionClaims
from nou.services.network import site_zone

ISP_WRITE = require_roles("isp_owner", "isp_admin")
router = APIRouter(tags=["isp"])


class ZoneCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=255)


class SiteCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    zone_id: uuid.UUID | None = None
    address: str | None = Field(default=None, max_length=255)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class RouterPlacement(BaseModel):
    site_id: uuid.UUID | None = None


@router.get("/zones")
async def list_zones(
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    return {"items": await site_zone.list_zones(context.session)}


@router.post("/zones", status_code=201)
async def create_zone(
    payload: ZoneCreate,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_WRITE),
) -> dict[str, object]:
    return await site_zone.create_zone(
        context.session, name=payload.name, description=payload.description
    )


@router.get("/sites")
async def list_sites(
    zone_id: uuid.UUID | None = Query(default=None),
    context: TenantContext = Depends(tenant_context),
) -> dict[str, object]:
    return {"items": await site_zone.list_sites(context.session, zone_id=zone_id)}


@router.post("/sites", status_code=201)
async def create_site(
    payload: SiteCreate,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_WRITE),
) -> dict[str, object]:
    return await site_zone.create_site(
        context.session,
        name=payload.name,
        zone_id=payload.zone_id,
        address=payload.address,
        latitude=payload.latitude,
        longitude=payload.longitude,
    )


@router.get("/coverage")
async def coverage(context: TenantContext = Depends(tenant_context)) -> dict[str, int]:
    return await site_zone.coverage(context.session)


@router.patch("/routers/{router_id}/site")
async def place_router(
    router_id: uuid.UUID,
    payload: RouterPlacement,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_WRITE),
) -> dict[str, object]:
    return await site_zone.assign_router(
        context.session, router_id=router_id, site_id=payload.site_id
    )
