"""Field-level encryption for provider credentials and router secrets.

AES-256-GCM with a per-tenant, per-purpose key derived via HKDF. The envelope
records the key id so rotation is possible without re-encrypting every row at
once. A database breach alone does not expose credentials: the master key lives
in the secret store, not in the database.

Specification: Chapter 23 §23.9.1, Chapter 9 §9.4.2, Chapter 11 §11.6.4.
"""

from __future__ import annotations

import base64
import binascii
import os
from typing import Final

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from nou.config import get_settings
from nou.core.security.secrets import derive_tenant_key

_VERSION: Final = "v1"
_NONCE_BYTES: Final = 12


class EncryptionError(Exception):
    """Decryption failed: wrong key, tampered ciphertext, or malformed envelope."""


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unb64(value: str) -> bytes:
    try:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except (binascii.Error, ValueError) as exc:
        raise EncryptionError("malformed ciphertext") from exc


def encrypt_field(
    plaintext: str,
    *,
    tenant_id: str,
    purpose: str,
    context: bytes | None = None,
) -> str:
    """Return ``v1.<key_id>.<nonce>.<ciphertext>``.

    ``context`` is authenticated but not stored (use it to bind a ciphertext to
    a record, e.g. the router serial number).
    """
    settings = get_settings()
    key = derive_tenant_key(tenant_id, purpose=purpose)
    nonce = os.urandom(_NONCE_BYTES)
    aad = context or f"{tenant_id}:{purpose}".encode()
    ciphertext = AESGCM(key).encrypt(nonce, plaintext.encode(), aad)
    return ".".join(
        (_VERSION, settings.field_encryption_key_id, _b64(nonce), _b64(ciphertext))
    )


def decrypt_field(
    envelope: str,
    *,
    tenant_id: str,
    purpose: str,
    context: bytes | None = None,
) -> str:
    try:
        version, key_id, nonce_b64, ciphertext_b64 = envelope.split(".")
    except ValueError as exc:
        raise EncryptionError("malformed envelope") from exc
    if version != _VERSION:
        raise EncryptionError("unsupported envelope version")
    if key_id != get_settings().field_encryption_key_id:
        raise EncryptionError("unknown key id")

    key = derive_tenant_key(tenant_id, purpose=purpose)
    aad = context or f"{tenant_id}:{purpose}".encode()
    try:
        plaintext = AESGCM(key).decrypt(
            _unb64(nonce_b64), _unb64(ciphertext_b64), aad
        )
    except InvalidTag as exc:
        raise EncryptionError("authentication failed") from exc
    return plaintext.decode()


def encrypt_provider_credentials(
    payload: str, *, tenant_id: str, provider: str
) -> str:
    """Purpose-bound helper for payment provider credentials."""
    return encrypt_field(
        payload, tenant_id=tenant_id, purpose=f"payment-provider:{provider}"
    )


def decrypt_provider_credentials(
    envelope: str, *, tenant_id: str, provider: str
) -> str:
    return decrypt_field(
        envelope, tenant_id=tenant_id, purpose=f"payment-provider:{provider}"
    )


def encrypt_router_secret(secret: str, *, tenant_id: str, router_id: str) -> str:
    """Router secrets are bound to the router identity in the AAD."""
    return encrypt_field(
        secret,
        tenant_id=tenant_id,
        purpose="router-secret",
        context=f"{tenant_id}:router:{router_id}".encode(),
    )


def decrypt_router_secret(
    envelope: str, *, tenant_id: str, router_id: str
) -> str:
    return decrypt_field(
        envelope,
        tenant_id=tenant_id,
        purpose="router-secret",
        context=f"{tenant_id}:router:{router_id}".encode(),
    )
