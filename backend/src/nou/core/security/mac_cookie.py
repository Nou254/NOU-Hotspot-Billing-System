"""The captive portal's signed device token.

The router sets a MAC cookie (or appends a URL token when a CNA strips
cookies). The token identifies a device on a specific router — never a
subscriber. It is signed with HMAC-SHA256 and carries a nonce and expiry, so a
captured token cannot be replayed beyond its short lifetime.

Specification: Chapter 17 §17.3, Chapter 22 §22.4.5.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import secrets
import time
import uuid
from dataclasses import dataclass
from typing import Any

_TOKEN_TTL_SECONDS = 900
_MAC_RE_LENGTH = 17


class MacCookieError(Exception):
    """Invalid, expired, or tampered captive token."""


@dataclass(frozen=True, slots=True)
class DeviceIdentity:
    tenant_id: str
    router_id: str
    mac_address: str
    nonce: str
    issued_at: int
    expires_at: int


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unb64url(value: str) -> bytes:
    try:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except (binascii.Error, ValueError) as exc:
        raise MacCookieError("malformed token encoding") from exc


def _sign(payload: str, secret: str) -> str:
    return _b64url(hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest())


def issue_device_token(
    *,
    tenant_id: str,
    router_id: str,
    mac_address: str,
    secret: str,
    ttl_seconds: int = _TOKEN_TTL_SECONDS,
) -> str:
    """Create ``<payload>.<signature>`` for the router to set as a cookie."""
    mac = mac_address.strip().lower().replace("-", ":")
    if len(mac) != _MAC_RE_LENGTH or mac.count(":") != 5:
        raise MacCookieError("invalid MAC address")
    now = int(time.time())
    claims: dict[str, Any] = {
        "tid": tenant_id,
        "rid": router_id,
        "mac": mac,
        "nonce": uuid.uuid4().hex,
        "iat": now,
        "exp": now + ttl_seconds,
    }
    payload = _b64url(json.dumps(claims, separators=(",", ":")).encode())
    return f"{payload}.{_sign(payload, secret)}"


def verify_device_token(token: str, *, secret: str) -> DeviceIdentity:
    try:
        payload, signature = token.split(".")
    except ValueError as exc:
        raise MacCookieError("malformed token") from exc

    if not hmac.compare_digest(_sign(payload, secret), signature):
        raise MacCookieError("invalid signature")

    try:
        claims: dict[str, Any] = json.loads(_unb64url(payload))
    except json.JSONDecodeError as exc:
        raise MacCookieError("invalid claims") from exc

    if int(claims.get("exp", 0)) <= int(time.time()):
        raise MacCookieError("token expired")

    mac = str(claims.get("mac", ""))
    if len(mac) != _MAC_RE_LENGTH or mac.count(":") != 5:
        raise MacCookieError("invalid MAC address")

    tenant_id = str(claims.get("tid", ""))
    router_id = str(claims.get("rid", ""))
    if not tenant_id or not router_id:
        raise MacCookieError("missing tenant or router claim")

    return DeviceIdentity(
        tenant_id=tenant_id,
        router_id=router_id,
        mac_address=mac,
        nonce=str(claims.get("nonce", "")),
        issued_at=int(claims.get("iat", 0)),
        expires_at=int(claims.get("exp", 0)),
    )


def generate_router_secret() -> str:
    """Per-router HMAC secret, stored encrypted in the secrets manager."""
    return secrets.token_urlsafe(48)
