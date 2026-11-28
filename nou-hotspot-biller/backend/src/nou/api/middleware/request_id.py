"""Request ID middleware: correlation for logs, errors and support.

A client-supplied ``X-Request-Id`` is accepted only if it is a short, safe
token; otherwise the platform generates one.
"""

from __future__ import annotations

import re
import uuid

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from nou.core.errors import ErrorCode, NouError
from nou.core.observability.logging import request_id_var

_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._:-]{8,80}$")


def new_request_id() -> str:
    return f"req_{uuid.uuid4().hex}"


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        supplied = request.headers.get("X-Request-Id", "")
        request_id = supplied if _SAFE_REQUEST_ID.match(supplied) else new_request_id()
        request.state.request_id = request_id
        token = request_id_var.set(request_id)
        try:
            response = await call_next(request)
        finally:
            request_id_var.reset(token)
        response.headers["X-Request-Id"] = request_id
        return response


def require_request_id(request: Request) -> str:
    value = getattr(request.state, "request_id", None)
    if not value:
        raise NouError(ErrorCode.INTERNAL_ERROR, detail="request context missing")
    return str(value)
