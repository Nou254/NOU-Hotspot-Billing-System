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
    """AWS Secrets Manager via the signed JSON API.

    Uses the credentials configured for the task (env or instance role) and the
    regional endpoint, so no SDK is required. The value is returned from the
    ``SecretString`` field; a binary secret is rejected.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._region = settings.aws_region
        self._access_key = settings.aws_access_key_id
        self._secret_key = settings.aws_secret_access_key
        if not (self._access_key and self._secret_key):
            raise RuntimeError(
                "aws_secrets_manager requires aws_access_key_id and aws_secret_access_key"
            )

    def get(self, name: str) -> str:
        import json

        import httpx

        from nou.adapters.notification import _sigv4_headers

        host = f"secretsmanager.{self._region}.amazonaws.com"
        body = json.dumps({"SecretId": name})
        headers = _sigv4_headers(
            service="secretsmanager",
            region=self._region,
            host=host,
            path="/",
            payload=body.encode(),
            access_key=self._access_key,
            secret_key=self._secret_key,
        )
        headers["X-Amz-Target"] = "secretsmanager.GetSecretValue"
        with httpx.Client(timeout=10.0) as client:
            response = client.post(f"https://{host}/", content=body, headers=headers)
        if response.status_code != 200:
            raise KeyError(f"secret {name} could not be read ({response.status_code})")
        payload = response.json()
        if "SecretString" not in payload:
            raise KeyError(f"secret {name} has no string value")
        return str(payload["SecretString"])


class VaultSecrets:
    """HashiCorp Vault KV v2 read through the HTTP API."""

    def __init__(self) -> None:
        settings = get_settings()
        self._addr = (settings.vault_addr or "").rstrip("/")
        self._token = settings.vault_token
        self._mount = settings.vault_kv_mount
        if not (self._addr and self._token):
            raise RuntimeError("vault requires vault_addr and vault_token")

    def get(self, name: str) -> str:
        import httpx

        url = f"{self._addr}/v1/{self._mount}/data/{name}"
        with httpx.Client(timeout=10.0) as client:
            response = client.get(url, headers={"X-Vault-Token": self._token})
        if response.status_code != 200:
            raise KeyError(f"secret {name} could not be read ({response.status_code})")
        data = response.json().get("data", {}).get("data", {})
        if "value" not in data:
            raise KeyError(f"secret {name} has no value field")
        return str(data["value"])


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
