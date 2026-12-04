"""OpenAPI document customisation.

The public document carries the platform's error contract and the three
authentication schemes. It never exposes internal admin-only paths to the
customer audience — those are tagged and filtered by the docs host.

Specification: Chapter 22 §22.2, §22.6.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

DESCRIPTION = """
N.O.U. Hotspot Biller API.

- All amounts are integer minor units in KES; there is no currency field.
- Every tenant-scoped request is bound to one tenant by subdomain and JWT claim.
- Errors use RFC 7807 with a stable `error_code`.
- Write endpoints accept `Idempotency-Key` where the contract requires it.
""".strip()


def build_openapi_schema(app: FastAPI) -> dict[str, Any]:
    if app.openapi_schema:
        return app.openapi_schema

    schema = get_openapi(
        title="N.O.U. Hotspot Biller API",
        version="1.0.0",
        description=DESCRIPTION,
        routes=app.routes,
        servers=[
            {"url": "https://api.nouhb.ke", "description": "Production"},
            {"url": "https://staging-api.nouhb.ke", "description": "Staging"},
        ],
    )
    components = schema.setdefault("components", {})
    components.setdefault("securitySchemes", {}).update(
        {
            "sessionCookie": {
                "type": "apiKey",
                "in": "cookie",
                "name": "nou_session",
                "description": "HttpOnly session cookie for browser clients.",
            },
            "bearerSession": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
                "description": "Access token for native and server clients.",
            },
            "apiKey": {
                "type": "apiKey",
                "in": "header",
                "name": "X-API-Key",
                "description": "Scoped ISP API key. Never grants admin scopes.",
            },
        }
    )
    components.setdefault("schemas", {})["ProblemDetail"] = {
        "type": "object",
        "required": ["type", "title", "status", "detail", "error_code", "request_id"],
        "properties": {
            "type": {"type": "string", "format": "uri"},
            "title": {"type": "string"},
            "status": {"type": "integer"},
            "detail": {"type": "string"},
            "instance": {"type": "string"},
            "error_code": {"type": "string"},
            "request_id": {"type": "string"},
            "errors": {"type": "array", "items": {"type": "object"}},
        },
    }
    app.openapi_schema = schema
    return schema
