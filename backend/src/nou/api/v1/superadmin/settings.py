"""Global platform settings.

Settings are JSON documents keyed by purpose. Writes are audited and restricted
to platform administrators.

Specification: Chapter 24 §24.6.
"""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import require_roles
from nou.api.v1._common import audit_platform
from nou.core.database import get_session_factory
from nou.core.security.jwt import SessionClaims

NOU_WRITE = require_roles("nou_admin", "nou_superadmin")
router = APIRouter(prefix="/settings", tags=["superadmin"])


class SettingUpdate(BaseModel):
    value: dict[str, object]
    description: str | None = Field(default=None, max_length=255)


@router.get("")
async def list_settings() -> dict[str, object]:
    async with get_session_factory()() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT key, value, description, updated_by, updated_at "
                    "FROM public.global_settings ORDER BY key"
                )
            )
        ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.put("/{key}")
async def set_setting(
    key: str,
    payload: SettingUpdate,
    principal: SessionClaims = Depends(NOU_WRITE),
) -> dict[str, object]:
    async with get_session_factory()() as session:  # noqa: SIM117
        async with session.begin():
            row = (
                await session.execute(
                    text(
                        "INSERT INTO public.global_settings "
                        "(id, key, value, description, updated_by, created_at, updated_at) "
                        "VALUES (:id, :key, CAST(:value AS jsonb), :description, :by, "
                        "now(), now()) "
                        "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, "
                        "description = COALESCE(EXCLUDED.description, "
                        "global_settings.description), "
                        "updated_by = EXCLUDED.updated_by, updated_at = now() "
                        "RETURNING key, value, description, updated_at"
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "key": key,
                        "value": json.dumps(payload.value),
                        "description": payload.description,
                        "by": principal.subject,
                    },
                )
            ).mappings().one()
            await audit_platform(
                session,
                actor_id=principal.subject,
                action="global_setting.updated",
                entity_type="global_setting",
                entity_id=key,
                after=payload.value,
            )
    return dict(row)
