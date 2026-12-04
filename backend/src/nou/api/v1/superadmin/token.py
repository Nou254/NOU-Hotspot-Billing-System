"""Router enrollment tokens.

The plaintext token is returned once at issue; only its hash is stored. A token
is bound to one router serial and expires.

Specification: Chapter 7 §7.4.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import require_roles
from nou.api.v1._common import audit_platform
from nou.core.database import get_session_factory
from nou.core.security.jwt import SessionClaims
from nou.services.network import enrollment

NOU_WRITE = require_roles("nou_admin", "nou_superadmin")
router = APIRouter(prefix="/enrollment-tokens", tags=["superadmin"])


class TokenIssue(BaseModel):
    tenant_id: uuid.UUID
    router_serial: str = Field(min_length=2, max_length=64)
    ttl_hours: int = Field(default=24, ge=1, le=168)


@router.get("")
async def list_tokens(
    tenant_id: uuid.UUID = Query(...),
    limit: int = Query(100, ge=1, le=500),
) -> dict[str, object]:
    async with get_session_factory()() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT id, tenant_id, router_serial, expires_at, used_at, "
                    "issued_by, created_at FROM public.enrollment_tokens "
                    "WHERE tenant_id = :tenant ORDER BY created_at DESC LIMIT :limit"
                ),
                {"tenant": str(tenant_id), "limit": limit},
            )
        ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.post("", status_code=201)
async def issue_token(
    payload: TokenIssue,
    principal: SessionClaims = Depends(NOU_WRITE),
) -> dict[str, object]:
    async with get_session_factory()() as session:  # noqa: SIM117
        async with session.begin():
            result = await enrollment.issue_token(
                session,
                tenant_id=payload.tenant_id,
                router_serial=payload.router_serial,
                issued_by=uuid.UUID(principal.subject),
                ttl_hours=payload.ttl_hours,
            )
            await audit_platform(
                session,
                actor_id=principal.subject,
                action="enrollment_token.issued",
                tenant_id=payload.tenant_id,
                entity_type="enrollment_token",
                entity_id=payload.router_serial,
                after={"expires_at": result["expires_at"]},
            )
    return result


@router.delete("/{token_id}")
async def revoke_token(
    token_id: uuid.UUID,
    principal: SessionClaims = Depends(NOU_WRITE),
) -> dict[str, object]:
    async with get_session_factory()() as session:  # noqa: SIM117
        async with session.begin():
            row = (
                await session.execute(
                    text(
                        "UPDATE public.enrollment_tokens SET used_at = now(), updated_at = now() "
                        "WHERE id = :id AND used_at IS NULL RETURNING id, tenant_id"
                    ),
                    {"id": str(token_id)},
                )
            ).mappings().first()
            if row is not None:
                await audit_platform(
                    session,
                    actor_id=principal.subject,
                    action="enrollment_token.revoked",
                    tenant_id=uuid.UUID(str(row["tenant_id"])),
                    entity_type="enrollment_token",
                    entity_id=str(token_id),
                )
    if row is None:
        from nou.core.errors import ErrorCode, NouError

        raise NouError(ErrorCode.NOT_FOUND, detail="Unused token not found.")
    return {"id": str(token_id), "revoked": True}
