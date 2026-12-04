"""Structured JSON logging with request/tenant correlation and redaction.

Never logged: passwords, tokens, API keys, card numbers, full PII (phones are
masked to the last four digits), WireGuard private keys, plaintext session IDs.

Specification: system requirements §6.1, Chapter 22 §22.13.1.
"""

from __future__ import annotations

import json
import logging
import re
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any, Final

from nou.config import get_settings

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
tenant_id_var: ContextVar[str | None] = ContextVar("tenant_id", default=None)
user_id_var: ContextVar[str | None] = ContextVar("user_id", default=None)

_PHONE_RE: Final = re.compile(r"(?<!\d)(?:\+?254|0)?([17]\d{8})(?!\d)")
_EMAIL_RE: Final = re.compile(r"([A-Za-z0-9._%+-])[A-Za-z0-9._%+-]*(@[A-Za-z0-9.-]+)")
_SENSITIVE_KEYS: Final = {
    "password",
    "password_hash",
    "token",
    "access_token",
    "refresh_token",
    "authorization",
    "cookie",
    "api_key",
    "secret",
    "card_token",
    "card_number",
    "cvv",
    "pin",
    "private_key",
}


def mask_phone(value: str) -> str:
    return _PHONE_RE.sub(lambda m: f"******{m.group(1)[-4:]}", value)


def mask_pii(value: str) -> str:
    return _EMAIL_RE.sub(r"\1***\2", mask_phone(value))


def _redact(key: str, value: Any) -> Any:
    if key.lower() in _SENSITIVE_KEYS:
        return "[redacted]"
    if isinstance(value, str):
        return mask_pii(value)
    if isinstance(value, dict):
        return {k: _redact(str(k), v) for k, v in value.items()}
    if isinstance(value, list):
        return [_redact(key, item) for item in value]
    return value


class JsonFormatter(logging.Formatter):
    """One JSON object per line; the aggregation store indexes these fields."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "service": get_settings().service_name,
            "logger": record.name,
            "message": mask_pii(record.getMessage()),
            "request_id": request_id_var.get(),
            "tenant_id": tenant_id_var.get(),
            "user_id": user_id_var.get(),
        }
        if record.exc_info:
            # The traceback goes to the log store, never to an API client.
            payload["exception"] = self.formatException(record.exc_info)
        for key, value in record.__dict__.items():
            if key in payload or key.startswith("_") or key in {
                "args", "msg", "levelname", "levelno", "pathname", "filename",
                "module", "exc_info", "exc_text", "stack_info", "lineno",
                "funcName", "created", "msecs", "relativeCreated", "thread",
                "threadName", "processName", "process", "name", "taskName",
            }:
                continue
            payload[key] = _redact(key, value)
        return json.dumps(payload, default=str, separators=(",", ":"))


def configure_logging() -> None:
    settings = get_settings()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(settings.log_level)

    # Access logs are handled by the request middleware; silence duplicates.
    logging.getLogger("uvicorn.access").disabled = True
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
