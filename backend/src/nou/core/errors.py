"""RFC 7807 problem details and the platform's stable error codes.

Error responses never include stack traces, internal identifiers, sensitive
values, or another tenant's data. The ``request_id`` is the client's link to
the server logs (Chapter 22 §22.6.5).

Specification: Chapter 22 §22.6, Chapter 23 §23.1 (fail secure).
"""

from __future__ import annotations

import logging
from enum import StrEnum
from typing import Any, Final, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

PROBLEM_BASE_URI: Final = "https://api.nouhb.ke/errors"


class ErrorCode(StrEnum):
    """The complete Chapter 22 error taxonomy."""

    # Authentication and authorization
    UNAUTHENTICATED = "UNAUTHENTICATED"
    SESSION_EXPIRED = "SESSION_EXPIRED"
    SESSION_REVOKED = "SESSION_REVOKED"
    MFA_REQUIRED = "MFA_REQUIRED"
    INVALID_API_KEY = "INVALID_API_KEY"
    FORBIDDEN = "FORBIDDEN"
    CROSS_TENANT_FORBIDDEN = "CROSS_TENANT_FORBIDDEN"
    IMPERSONATION_EXPIRED = "IMPERSONATION_EXPIRED"

    # Resources
    NOT_FOUND = "NOT_FOUND"
    CONFLICT = "CONFLICT"
    ALREADY_EXISTS = "ALREADY_EXISTS"
    GONE = "GONE"
    TENANT_ARCHIVED = "TENANT_ARCHIVED"
    TENANT_PENDING = "TENANT_PENDING"

    # Validation
    VALIDATION_FAILED = "VALIDATION_FAILED"
    INVALID_PHONE = "INVALID_PHONE"
    INVALID_EMAIL = "INVALID_EMAIL"
    INVALID_AMOUNT = "INVALID_AMOUNT"
    INVALID_DATE = "INVALID_DATE"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"
    INVALID_STATE_TRANSITION = "INVALID_STATE_TRANSITION"

    # Business logic
    TENANT_ENFORCEMENT_BLOCKED = "TENANT_ENFORCEMENT_BLOCKED"
    PAYMENT_CHANNEL_UNVERIFIED = "PAYMENT_CHANNEL_UNVERIFIED"
    PACKAGE_VERSION_LOCKED = "PACKAGE_VERSION_LOCKED"
    PACKAGE_NOT_AVAILABLE = "PACKAGE_NOT_AVAILABLE"
    SUBSCRIPTION_STATE_INVALID = "SUBSCRIPTION_STATE_INVALID"
    INVOICE_NOT_EDITABLE = "INVOICE_NOT_EDITABLE"
    DISPUTE_ALREADY_OPEN = "DISPUTE_ALREADY_OPEN"
    ROUTER_OFFLINE = "ROUTER_OFFLINE"
    COMMAND_EXPIRED = "COMMAND_EXPIRED"
    MAX_RETRIES_EXCEEDED = "MAX_RETRIES_EXCEEDED"
    OTP_RATE_LIMITED = "OTP_RATE_LIMITED"
    OTP_EXPIRED = "OTP_EXPIRED"
    OTP_INVALID = "OTP_INVALID"
    VOUCHER_INVALID = "VOUCHER_INVALID"
    VOUCHER_ALREADY_USED = "VOUCHER_ALREADY_USED"

    # Rate and dependency
    RATE_LIMITED = "RATE_LIMITED"
    PAYLOAD_TOO_LARGE = "PAYLOAD_TOO_LARGE"
    SMS_PROVIDER_UNAVAILABLE = "SMS_PROVIDER_UNAVAILABLE"
    PAYMENT_PROVIDER_UNAVAILABLE = "PAYMENT_PROVIDER_UNAVAILABLE"
    DATABASE_UNAVAILABLE = "DATABASE_UNAVAILABLE"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"

    # Server
    INTERNAL_ERROR = "INTERNAL_ERROR"
    CONFIGURATION_ERROR = "CONFIGURATION_ERROR"


_DEFAULT_STATUS: Final[dict[ErrorCode, int]] = {
    ErrorCode.UNAUTHENTICATED: 401,
    ErrorCode.SESSION_EXPIRED: 401,
    ErrorCode.SESSION_REVOKED: 401,
    ErrorCode.MFA_REQUIRED: 401,
    ErrorCode.INVALID_API_KEY: 401,
    ErrorCode.FORBIDDEN: 403,
    ErrorCode.CROSS_TENANT_FORBIDDEN: 404,
    ErrorCode.IMPERSONATION_EXPIRED: 401,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.CONFLICT: 409,
    ErrorCode.ALREADY_EXISTS: 409,
    ErrorCode.GONE: 410,
    ErrorCode.TENANT_ARCHIVED: 410,
    ErrorCode.TENANT_PENDING: 403,
    ErrorCode.VALIDATION_FAILED: 422,
    ErrorCode.INVALID_PHONE: 422,
    ErrorCode.INVALID_EMAIL: 422,
    ErrorCode.INVALID_AMOUNT: 422,
    ErrorCode.INVALID_DATE: 422,
    ErrorCode.MISSING_REQUIRED_FIELD: 422,
    ErrorCode.INVALID_STATE_TRANSITION: 409,
    ErrorCode.TENANT_ENFORCEMENT_BLOCKED: 403,
    ErrorCode.PAYMENT_CHANNEL_UNVERIFIED: 409,
    ErrorCode.PACKAGE_VERSION_LOCKED: 409,
    ErrorCode.PACKAGE_NOT_AVAILABLE: 409,
    ErrorCode.SUBSCRIPTION_STATE_INVALID: 409,
    ErrorCode.INVOICE_NOT_EDITABLE: 409,
    ErrorCode.DISPUTE_ALREADY_OPEN: 409,
    ErrorCode.ROUTER_OFFLINE: 409,
    ErrorCode.COMMAND_EXPIRED: 409,
    ErrorCode.MAX_RETRIES_EXCEEDED: 409,
    ErrorCode.OTP_RATE_LIMITED: 429,
    ErrorCode.OTP_EXPIRED: 422,
    ErrorCode.OTP_INVALID: 422,
    ErrorCode.VOUCHER_INVALID: 422,
    ErrorCode.VOUCHER_ALREADY_USED: 409,
    ErrorCode.RATE_LIMITED: 429,
    ErrorCode.PAYLOAD_TOO_LARGE: 413,
    ErrorCode.SMS_PROVIDER_UNAVAILABLE: 503,
    ErrorCode.PAYMENT_PROVIDER_UNAVAILABLE: 503,
    ErrorCode.DATABASE_UNAVAILABLE: 500,
    ErrorCode.SERVICE_UNAVAILABLE: 503,
    ErrorCode.INTERNAL_ERROR: 500,
    ErrorCode.CONFIGURATION_ERROR: 500,
}

_TITLES: Final[dict[ErrorCode, str]] = {
    ErrorCode.UNAUTHENTICATED: "Authentication required",
    ErrorCode.SESSION_EXPIRED: "Session expired",
    ErrorCode.SESSION_REVOKED: "Session revoked",
    ErrorCode.MFA_REQUIRED: "Multi-factor authentication required",
    ErrorCode.INVALID_API_KEY: "Invalid API key",
    ErrorCode.FORBIDDEN: "Forbidden",
    ErrorCode.CROSS_TENANT_FORBIDDEN: "Not found",
    ErrorCode.IMPERSONATION_EXPIRED: "Impersonation session expired",
    ErrorCode.NOT_FOUND: "Not found",
    ErrorCode.CONFLICT: "Conflict",
    ErrorCode.ALREADY_EXISTS: "Already exists",
    ErrorCode.GONE: "Gone",
    ErrorCode.TENANT_ARCHIVED: "Tenant archived",
    ErrorCode.TENANT_PENDING: "Tenant pending verification",
    ErrorCode.VALIDATION_FAILED: "Validation failed",
    ErrorCode.INVALID_PHONE: "Invalid phone number",
    ErrorCode.INVALID_EMAIL: "Invalid email address",
    ErrorCode.INVALID_AMOUNT: "Invalid amount",
    ErrorCode.INVALID_DATE: "Invalid date",
    ErrorCode.MISSING_REQUIRED_FIELD: "Missing required field",
    ErrorCode.INVALID_STATE_TRANSITION: "Invalid state transition",
    ErrorCode.TENANT_ENFORCEMENT_BLOCKED: "Tenant provisioning is blocked",
    ErrorCode.PAYMENT_CHANNEL_UNVERIFIED: "Payment channel is not verified",
    ErrorCode.PACKAGE_VERSION_LOCKED: "Package version is locked",
    ErrorCode.PACKAGE_NOT_AVAILABLE: "Package is not available",
    ErrorCode.SUBSCRIPTION_STATE_INVALID: "Subscription state does not permit this action",
    ErrorCode.INVOICE_NOT_EDITABLE: "Invoice is not editable",
    ErrorCode.DISPUTE_ALREADY_OPEN: "A dispute is already open",
    ErrorCode.ROUTER_OFFLINE: "Router is offline",
    ErrorCode.COMMAND_EXPIRED: "Provisioning command expired",
    ErrorCode.MAX_RETRIES_EXCEEDED: "Provisioning retries exhausted",
    ErrorCode.OTP_RATE_LIMITED: "Too many OTP requests",
    ErrorCode.OTP_EXPIRED: "OTP expired",
    ErrorCode.OTP_INVALID: "OTP is invalid",
    ErrorCode.VOUCHER_INVALID: "Voucher is invalid",
    ErrorCode.VOUCHER_ALREADY_USED: "Voucher already used",
    ErrorCode.RATE_LIMITED: "Too many requests",
    ErrorCode.PAYLOAD_TOO_LARGE: "Request body too large",
    ErrorCode.SMS_PROVIDER_UNAVAILABLE: "SMS provider unavailable",
    ErrorCode.PAYMENT_PROVIDER_UNAVAILABLE: "Payment provider unavailable",
    ErrorCode.DATABASE_UNAVAILABLE: "Database unavailable",
    ErrorCode.SERVICE_UNAVAILABLE: "Service unavailable",
    ErrorCode.INTERNAL_ERROR: "Internal error",
    ErrorCode.CONFIGURATION_ERROR: "Configuration error",
}


class ValidationIssue(BaseModel):
    field: str
    code: str
    message: str


class ProblemDetail(BaseModel):
    """The RFC 7807 body, plus the platform's stable code and request id."""

    type: str
    title: str
    status: int
    detail: str
    instance: str
    error_code: ErrorCode
    errors: list[ValidationIssue] = Field(default_factory=list)
    request_id: str


class NouError(Exception):
    """A deliberate, client-safe error raised by application code."""

    def __init__(
        self,
        code: ErrorCode,
        *,
        detail: str | None = None,
        status_code: int | None = None,
        title: str | None = None,
        errors: list[ValidationIssue] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.code = code
        self.status_code = status_code or _DEFAULT_STATUS[code]
        self.detail = detail or _TITLES[code]
        self.title = title or _TITLES[code]
        self.errors = errors or []
        self.headers = headers or {}
        super().__init__(f"{code}: {self.detail}")

    @property
    def type_uri(self) -> str:
        slug = self.code.value.lower().replace("_", "-")
        return f"{PROBLEM_BASE_URI}/{slug}"


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "") or request.headers.get(
        "X-Request-Id", ""
    )


def problem_response(
    request: Request,
    error: NouError,
    *,
    instance: str | None = None,
) -> JSONResponse:
    body = ProblemDetail(
        type=error.type_uri,
        title=error.title,
        status=error.status_code,
        detail=error.detail,
        instance=instance or request.url.path,
        error_code=error.code,
        errors=error.errors,
        request_id=_request_id(request),
    )
    headers = dict(error.headers)
    headers.setdefault("Content-Type", "application/problem+json")
    return JSONResponse(
        status_code=error.status_code,
        content=body.model_dump(mode="json"),
        headers=headers,
    )


async def nou_error_handler(request: Request, exc: Exception) -> JSONResponse:
    exc = cast(NouError, exc)
    if exc.status_code >= 500:
        logger.exception(
            "application error",
            extra={"error_code": exc.code.value, "request_id": _request_id(request)},
        )
    return problem_response(request, exc)


async def validation_error_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    exc = cast(RequestValidationError, exc)
    issues = [
        ValidationIssue(
            field=".".join(str(part) for part in error.get("loc", ()) if part != "body"),
            code=str(error.get("type", "VALIDATION_FAILED")).upper(),
            message=str(error.get("msg", "Invalid value.")),
        )
        for error in exc.errors()
    ]
    return problem_response(
        request,
        NouError(
            ErrorCode.VALIDATION_FAILED,
            detail="The request contains invalid values.",
            errors=issues,
        ),
    )


async def http_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    exc = cast(StarletteHTTPException, exc)
    code = {
        401: ErrorCode.UNAUTHENTICATED,
        403: ErrorCode.FORBIDDEN,
        404: ErrorCode.NOT_FOUND,
        405: ErrorCode.FORBIDDEN,
        409: ErrorCode.CONFLICT,
        410: ErrorCode.GONE,
        429: ErrorCode.RATE_LIMITED,
        503: ErrorCode.SERVICE_UNAVAILABLE,
    }.get(exc.status_code, ErrorCode.INTERNAL_ERROR)
    headers = dict(getattr(exc, "headers", None) or {})
    # Server-side HTTPExceptions can carry exception text. Never forward a 5xx
    # detail to the client; the request id is the link to the logs.
    detail = (
        "An unexpected error occurred. Quote the request id to support."
        if exc.status_code >= 500
        else str(exc.detail)
    )
    return problem_response(
        request,
        NouError(code, detail=detail, headers=headers),
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception(
        "unhandled error",
        extra={"request_id": _request_id(request), "path": request.url.path},
    )
    return problem_response(
        request,
        NouError(
            ErrorCode.INTERNAL_ERROR,
            detail="An unexpected error occurred. Quote the request id to support.",
        ),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Install the sanitising handlers. Order is irrelevant; types are exact."""
    app.add_exception_handler(NouError, nou_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)


def error_body(code: ErrorCode, detail: str | None = None) -> dict[str, Any]:
    """Small helper for tests and internal callers that need the shape only."""
    return {
        "error_code": code.value,
        "title": _TITLES[code],
        "status": _DEFAULT_STATUS[code],
        "detail": detail or _TITLES[code],
    }
