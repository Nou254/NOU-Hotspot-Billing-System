"""JWT issuance and verification for the three session schemes.

RS256 only in staging and production. The token carries the tenant claim that
the API's tenant middleware checks; a token whose ``tenant_id`` does not match
the request's tenant is rejected (Chapter 22 §22.4.2).

Specification: Chapter 22 §22.4.2–22.4.4, Chapter 23 §23.5.1.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import time
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any, Final

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from nou.config import get_settings

_HEADER: Final[dict[str, str]] = {"alg": "RS256", "typ": "JWT"}


class TokenKind(StrEnum):
    STAFF = "staff"
    SUBSCRIBER = "subscriber"
    SUPERADMIN = "superadmin"
    API_KEY = "api_key"
    REFRESH = "refresh"
    IMPERSONATION = "impersonation"


class TokenError(Exception):
    """Any token failure. The reason is for logs, never for the client."""


@dataclass(frozen=True, slots=True)
class SessionClaims:
    """The authenticated principal carried by an access token."""

    subject: str
    kind: TokenKind
    tenant_id: str | None
    role: str | None
    session_id: str
    issued_at: int
    expires_at: int
    mfa_verified: bool = False
    impersonator_id: str | None = None
    impersonation_session_id: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    padding_needed = "=" * (-len(value) % 4)
    try:
        return base64.urlsafe_b64decode(value + padding_needed)
    except (binascii.Error, ValueError) as exc:
        raise TokenError("invalid base64url segment") from exc


def _load_private_key() -> rsa.RSAPrivateKey:
    settings = get_settings()
    if settings.jwt_private_key_path:
        key = serialization.load_pem_private_key(
            Path(settings.jwt_private_key_path).read_bytes(), password=None
        )
        if not isinstance(key, rsa.RSAPrivateKey):
            raise TokenError("JWT private key is not an RSA key")
        return key
    raise TokenError(
        "RS256 requires JWT_PRIVATE_KEY_PATH; set it or run with ENVIRONMENT=local"
    )


def _load_public_key() -> rsa.RSAPublicKey:
    settings = get_settings()
    if settings.jwt_public_key_path:
        key = serialization.load_pem_public_key(
            Path(settings.jwt_public_key_path).read_bytes()
        )
        if not isinstance(key, rsa.RSAPublicKey):
            raise TokenError("JWT public key is not an RSA key")
        return key
    return _load_private_key().public_key()


def _sign(signing_input: bytes) -> bytes:
    settings = get_settings()
    if settings.jwt_algorithm == "RS256" and settings.jwt_private_key_path:
        return _load_private_key().sign(
            signing_input, padding.PKCS1v15(), hashes.SHA256()
        )
    if settings.is_production:
        raise TokenError("refusing to sign with HS256 in production")
    # Local/test fallback: HMAC with the shared secret, never used in production.
    return hmac.new(settings.secret_key.encode(), signing_input, hashlib.sha256).digest()


def _verify(signing_input: bytes, signature: bytes) -> None:
    settings = get_settings()
    if settings.jwt_algorithm == "RS256" and settings.jwt_public_key_path:
        try:
            _load_public_key().verify(
                signature, signing_input, padding.PKCS1v15(), hashes.SHA256()
            )
            return
        except InvalidSignature as exc:
            raise TokenError("invalid signature") from exc
    if settings.is_production:
        raise TokenError("refusing to verify with HS256 in production")
    expected = hmac.new(
        settings.secret_key.encode(), signing_input, hashlib.sha256
    ).digest()
    if not hmac.compare_digest(expected, signature):
        raise TokenError("invalid signature")


def encode_token(
    *,
    subject: str,
    kind: TokenKind,
    session_id: str,
    tenant_id: str | None = None,
    role: str | None = None,
    mfa_verified: bool = False,
    ttl_seconds: int | None = None,
    impersonator_id: str | None = None,
    impersonation_session_id: str | None = None,
    extra: dict[str, Any] | None = None,
) -> str:
    """Create a signed JWT. The caller supplies the session ID (``jti``)."""
    settings = get_settings()
    now = int(time.time())
    ttl = ttl_seconds or (
        settings.jwt_subscriber_ttl_seconds
        if kind is TokenKind.SUBSCRIBER
        else settings.jwt_staff_ttl_seconds
    )
    payload: dict[str, Any] = {
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "sub": subject,
        "iat": now,
        "exp": now + ttl,
        "jti": session_id,
        "kind": kind.value,
        "mfa_verified": mfa_verified,
    }
    if tenant_id is not None:
        payload["tenant_id"] = tenant_id
    if role is not None:
        payload["role"] = role
    if impersonator_id is not None:
        payload["impersonator_id"] = impersonator_id
    if impersonation_session_id is not None:
        payload["impersonation_session_id"] = impersonation_session_id
    if extra:
        payload.update(extra)

    header = dict(_HEADER)
    if settings.jwt_algorithm != "RS256" or not settings.jwt_private_key_path:
        header["alg"] = "HS256"
    encoded_header = _b64url_encode(json.dumps(header, separators=(",", ":")).encode())
    encoded_payload = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{encoded_header}.{encoded_payload}".encode()
    signature = _sign(signing_input)
    return f"{encoded_header}.{encoded_payload}.{_b64url_encode(signature)}"


def decode_token(token: str, *, expected_kind: TokenKind | None = None) -> SessionClaims:
    """Verify signature, issuer, audience, expiry and optional token kind."""
    settings = get_settings()
    try:
        encoded_header, encoded_payload, encoded_signature = token.split(".")
    except ValueError as exc:
        raise TokenError("malformed token") from exc

    header = json.loads(_b64url_decode(encoded_header))
    if header.get("alg") not in {"RS256", "HS256"}:
        raise TokenError("unsupported algorithm")
    if header.get("alg") != settings.jwt_algorithm and not settings.is_test:
        raise TokenError("unexpected algorithm")

    _verify(
        f"{encoded_header}.{encoded_payload}".encode(),
        _b64url_decode(encoded_signature),
    )

    try:
        payload: dict[str, Any] = json.loads(_b64url_decode(encoded_payload))
    except json.JSONDecodeError as exc:
        raise TokenError("invalid payload") from exc

    if payload.get("iss") != settings.jwt_issuer:
        raise TokenError("invalid issuer")
    if payload.get("aud") != settings.jwt_audience:
        raise TokenError("invalid audience")
    if int(payload.get("exp", 0)) <= int(time.time()):
        raise TokenError("token expired")

    kind = TokenKind(str(payload.get("kind", "")))
    if expected_kind is not None and kind is not expected_kind:
        raise TokenError("wrong token kind")

    return SessionClaims(
        subject=str(payload["sub"]),
        kind=kind,
        tenant_id=payload.get("tenant_id"),
        role=payload.get("role"),
        session_id=str(payload["jti"]),
        issued_at=int(payload["iat"]),
        expires_at=int(payload["exp"]),
        mfa_verified=bool(payload.get("mfa_verified", False)),
        impersonator_id=payload.get("impersonator_id"),
        impersonation_session_id=payload.get("impersonation_session_id"),
    )


def issue_session(
    *,
    subject: str,
    kind: TokenKind,
    session_id: str,
    tenant_id: str | None,
    role: str | None,
    mfa_verified: bool = False,
    ttl_seconds: int | None = None,
) -> str:
    """Convenience wrapper used by the login/OTP services."""
    return encode_token(
        subject=subject,
        kind=kind,
        session_id=session_id,
        tenant_id=tenant_id,
        role=role,
        mfa_verified=mfa_verified,
        ttl_seconds=ttl_seconds,
    )
