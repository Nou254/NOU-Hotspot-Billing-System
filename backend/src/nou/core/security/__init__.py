"""Security package: JWT, MFA, OTP, API keys, captive tokens, secrets.

Specification: Chapter 22 §22.4, Chapter 23.
"""

from __future__ import annotations

from nou.core.security.api_keys import (
    ApiKeyScope,
    generate_api_key,
    has_scope,
    verify_api_key,
)
from nou.core.security.jwt import (
    SessionClaims,
    TokenError,
    TokenKind,
    decode_token,
    encode_token,
)
from nou.core.security.mac_cookie import (
    DeviceIdentity,
    MacCookieError,
    issue_device_token,
    verify_device_token,
)

__all__ = [
    "ApiKeyScope",
    "DeviceIdentity",
    "MacCookieError",
    "SessionClaims",
    "TokenError",
    "TokenKind",
    "decode_token",
    "encode_token",
    "generate_api_key",
    "has_scope",
    "issue_device_token",
    "verify_api_key",
    "verify_device_token",
]
