"""Secrets access and per-tenant key derivation.

Secrets come from the environment locally and from a managed store in staging
and production. They are never logged, never returned in an error, and never
sent to a browser. Provider credentials and WireGuard keys are additionally
encrypted at the field level (``nou.core.encryption``).

Specification: system requirements §5.4, Chapter 23 §23.9.1.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Final, Protocol

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from nou.config import get_settings

_REDACTED: Final = "[redacted]"
_SENSITIVE_HINTS: Final = (
    "secret",
    "password",
    "token",
    "key",
    "passkey",
    "credential",
    "authorization",
    "cookie",
    "dsn",
    "url",
)


class SecretsBackend(Protocol):
    def get(self, name: str) -> str: ...


class EnvironmentSecrets:
    """Local/dev backend. Production rejects this backend at startup."""

    def get(self, name: str) -> str:
        value = os.environ.get(name)
        if value is None:
            raise KeyError(f"secret {name} is not configured")
        return value


class AwsSecretsManager:
    """Placeholder for the managed backend.

    Phase 1 deployment wires boto3 with the task role; the scaffold keeps the
    interface and fails closed rather than silently falling back to env.
    """

    def get(self, name: str) -> str:
        raise NotImplementedError(
            "AWS Secrets Manager backend is wired during Phase 1 deployment"
        )


class VaultSecrets:
    def get(self, name: str) -> str:
        raise NotImplementedError("Vault backend is wired during Phase 1 deployment")


@lru_cache(maxsize=1)
def get_secrets_backend() -> SecretsBackend:
    backend = get_settings().secrets_backend
    if backend == "aws_secrets_manager":
        return AwsSecretsManager()
    if backend == "vault":
        return VaultSecrets()
    if get_settings().is_production:
        raise RuntimeError("the env secrets backend is not permitted in production")
    return EnvironmentSecrets()


def get_secret(name: str) -> str:
    """Read a secret by name. Raises without echoing the value."""
    return get_secrets_backend().get(name)


def derive_tenant_key(tenant_id: str, *, purpose: str) -> bytes:
    """Derive a 32-byte key scoped to one tenant and one purpose.

    The master key never leaves the secret store; a database breach alone
    cannot decrypt tenant credentials.
    """
    master = get_settings().field_encryption_key.encode()
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=tenant_id.encode(),
        info=f"nou:{purpose}:v1".encode(),
    )
    return hkdf.derive(master)


def redact(value: str, *, visible: int = 4) -> str:
    """Mask a secret for logs: keep only the last few characters."""
    if len(value) <= visible:
        return _REDACTED
    return f"{'*' * (len(value) - visible)}{value[-visible:]}"


def looks_sensitive(field_name: str) -> bool:
    lowered = field_name.lower()
    return any(hint in lowered for hint in _SENSITIVE_HINTS)


def redact_mapping(data: dict[str, object]) -> dict[str, object]:
    """Recursively redact a mapping before logging or auditing."""
    result: dict[str, object] = {}
    for key, value in data.items():
        if looks_sensitive(key):
            result[key] = _REDACTED
        elif isinstance(value, dict):
            result[key] = redact_mapping(value)
        elif isinstance(value, list):
            result[key] = [
                redact_mapping(item) if isinstance(item, dict) else item
                for item in value
            ]
        else:
            result[key] = value
    return result
