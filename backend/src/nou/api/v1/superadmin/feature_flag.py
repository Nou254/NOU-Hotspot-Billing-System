"""Feature flags and deterministic rollout.

Specification: Chapter 4 §4.10.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from nou.api.deps.auth import require_roles
from nou.api.v1._common import audit_platform
from nou.core.database import get_session_factory
from nou.core.security.jwt import SessionClaims
from nou.services.tenant import feature_flag

NOU_WRITE = require_roles("nou_admin", "nou_superadmin")
router = APIRouter(prefix="/feature-flags", tags=["superadmin"])


class FlagUpdate(BaseModel):
    description: str | None = Field(default=None, max_length=255)
    enabled_globally: bool = False
    enabled_tenant_ids: list[str] = Field(default_factory=list)
    rollout_percent: int = Field(default=0, ge=0, le=100)


@router.get("")
async def list_flags() -> dict[str, object]:
    async with get_session_factory()() as session:
        return {"items": await feature_flag.list_flags(session)}


@router.put("/{key}")
async def upsert_flag(
    key: str,
    payload: FlagUpdate,
    principal: SessionClaims = Depends(NOU_WRITE),
) -> dict[str, object]:
    async with get_session_factory()() as session:  # noqa: SIM117
        async with session.begin():
            result = await feature_flag.upsert(
                session,
                key=key,
                description=payload.description,
                enabled_globally=payload.enabled_globally,
                enabled_tenant_ids=payload.enabled_tenant_ids,
                rollout_percent=payload.rollout_percent,
            )
            await audit_platform(
                session,
                actor_id=principal.subject,
                action="feature_flag.upserted",
                entity_type="feature_flag",
                entity_id=key,
                after=payload.model_dump(),
            )
    return result
