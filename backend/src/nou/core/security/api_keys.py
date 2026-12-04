"""API keys for the ISP public API.

Keys are shown once, stored as SHA-256 hashes, scoped, tenant-bound and
revocable. They can never hold ``admin:*`` scopes (Chapter 22 §22.4.6).

Specification: Chapter 22 §22.4.6, Chapter 23 §23.5.4.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from enum import StrEnum

_KEY_BYTES = 32
_PREFIX_LIVE = "nou_live_"
_PREFIX_TEST = "nou_test_"


class ApiKeyScope(StrEnum):
    SUBSCRIBERS_READ = "subscribers:read"
    SUBSCRIBERS_WRITE = "subscribers:write"
    PAYMENTS_READ = "payments:read"
    SUBSCRIPTIONS_READ = "subscriptions:read"
    SUBSCRIPTIONS_WRITE = "subscriptions:write"
    REPORTS_READ = "reports:read"
    WEBHOOKS_MANAGE = "webhooks:manage"


ALLOWED_SCOPES: frozenset[str] = frozenset(scope.value for scope in ApiKeyScope)


@dataclass(frozen=True, slots=True)
class GeneratedApiKey:
    """Returned once at creation; only ``key_hash`` is persisted."""

    plaintext: str
    key_hash: str
    display_prefix: str
    scopes: tuple[str, ...]


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def generate_api_key(
    *, scopes: list[str] | tuple[str, ...], live: bool = True
) -> GeneratedApiKey:
    invalid = set(scopes) - ALLOWED_SCOPES
    if invalid:
        raise ValueError(f"unknown or forbidden API key scopes: {sorted(invalid)}")
    if not scopes:
        raise ValueError("an API key must have at least one scope")
    prefix = _PREFIX_LIVE if live else _PREFIX_TEST
    secret = secrets.token_urlsafe(_KEY_BYTES)
    plaintext = f"{prefix}{secret}"
    return GeneratedApiKey(
        plaintext=plaintext,
        key_hash=_hash(plaintext),
        display_prefix=f"{plaintext[:16]}…",
        scopes=tuple(scopes),
    )


def hash_api_key(plaintext: str) -> str:
    return _hash(plaintext)


def verify_api_key(plaintext: str, stored_hash: str) -> bool:
    if not plaintext.startswith((_PREFIX_LIVE, _PREFIX_TEST)):
        return False
    return hmac.compare_digest(_hash(plaintext), stored_hash)


def has_scope(granted: tuple[str, ...] | list[str], required: str) -> bool:
    if required in granted:
        return True
    # A write scope implies its read scope.
    if required.endswith(":read"):
        return required.replace(":read", ":write") in granted
    return False
