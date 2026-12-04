"""ISP API key management.

Keys are generated once, stored as SHA-256 hashes and never returned again.
Only an owner or admin can mint one, and every change is audited.

Specification: Chapter 22 §22.4.6, Chapter 23 §23.5.4.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import text

from nou.api.deps.auth import require_roles
from nou.api.deps.tenant_context import TenantContext, tenant_context
from nou.api.v1._common import audit_tenant
from nou.core.errors import ErrorCode, NouError
from nou.core.security.api_keys import ALLOWED_SCOPES, generate_api_key
from nou.core.security.jwt import SessionClaims

ISP_ADMIN = require_roles("isp_owner", "isp_admin")
router = APIRouter(prefix="/auth", tags=["auth"])


class ApiKeyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    scopes: list[str] = Field(min_length=1)
    live: bool = True


@router.get("/api-keys", summary="List the tenant's API keys")
async def list_api_keys(
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    rows = (
        await context.session.execute(
            text(
                "SELECT id, name, display_prefix, scopes, is_active, created_at, "
                "last_used_at, revoked_at FROM api_keys ORDER BY created_at DESC"
            )
        )
    ).mappings().all()
    return {"items": [dict(row) for row in rows]}


@router.post("/api-keys", status_code=201, summary="Create an API key")
async def create_api_key(
    payload: ApiKeyCreate,
    request: Request,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    unknown = set(payload.scopes) - ALLOWED_SCOPES
    if unknown:
        raise NouError(
            ErrorCode.VALIDATION_FAILED,
            detail=f"Unknown or forbidden scopes: {sorted(unknown)}",
        )
    generated = generate_api_key(scopes=payload.scopes, live=payload.live)
    key_id = uuid.uuid4()
    await context.session.execute(
        text(
            "INSERT INTO api_keys "
            "(id, name, key_hash, display_prefix, scopes, is_active, created_by, "
            "created_at, updated_at) "
            "VALUES (:id, :name, :hash, :prefix, CAST(:scopes AS jsonb), true, :by, "
            "now(), now())"
        ),
        {
            "id": str(key_id),
            "name": payload.name,
            "hash": generated.key_hash,
            "prefix": generated.display_prefix,
            "scopes": __import__("json").dumps(list(generated.scopes)),
            "by": principal.subject,
        },
    )
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="api_key.created",
        entity_type="api_key",
        entity_id=str(key_id),
        after={"name": payload.name, "scopes": list(generated.scopes)},
        ip_address=request.client.host if request.client else None,
    )
    # The plaintext key is shown exactly once, here.
    return {
        "id": str(key_id),
        "name": payload.name,
        "api_key": generated.plaintext,
        "display_prefix": generated.display_prefix,
        "scopes": list(generated.scopes),
    }


@router.delete("/api-keys/{key_id}", summary="Revoke an API key")
async def revoke_api_key(
    key_id: uuid.UUID,
    request: Request,
    context: TenantContext = Depends(tenant_context),
    principal: SessionClaims = Depends(ISP_ADMIN),
) -> dict[str, object]:
    row = (
        await context.session.execute(
            text(
                "UPDATE api_keys SET is_active = false, revoked_at = now(), updated_at = now() "
                "WHERE id = :id AND revoked_at IS NULL RETURNING id, name"
            ),
            {"id": str(key_id)},
        )
    ).mappings().first()
    if row is None:
        raise NouError(ErrorCode.NOT_FOUND, detail="API key not found or already revoked.")
    await audit_tenant(
        context.session,
        user_id=principal.subject,
        action="api_key.revoked",
        entity_type="api_key",
        entity_id=str(key_id),
        after={"name": row["name"]},
        ip_address=request.client.host if request.client else None,
    )
    return {"id": str(key_id), "revoked": True}
