"""Password hashing for ISP and N.O.U. staff.

PBKDF2-HMAC-SHA256 from the standard library: no native build step on the
developer's Windows machine, and the parameters are recorded in the hash so
they can be raised later without a migration.

Format: ``pbkdf2_sha256$<iterations>$<salt_b64>$<hash_b64>``.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from typing import Final

ALGORITHM: Final = "pbkdf2_sha256"
ITERATIONS: Final = 600_000
_SALT_BYTES: Final = 16


class PasswordError(ValueError):
    """The stored hash is malformed."""


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _unb64(value: str) -> bytes:
    return base64.b64decode(value.encode("ascii"), validate=True)


def hash_password(password: str, *, iterations: int = ITERATIONS) -> str:
    if len(password) < 8:
        raise ValueError("password must be at least 8 characters")
    salt = secrets.token_bytes(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return f"{ALGORITHM}${iterations}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, raw_iterations, salt_b64, digest_b64 = stored.split("$")
    except ValueError:
        return False
    if algorithm != ALGORITHM:
        return False
    try:
        iterations = int(raw_iterations)
        salt = _unb64(salt_b64)
        expected = _unb64(digest_b64)
    except (ValueError, TypeError):
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return hmac.compare_digest(candidate, expected)


def needs_rehash(stored: str) -> bool:
    try:
        algorithm, raw_iterations, _salt, _digest = stored.split("$")
    except ValueError:
        return True
    return algorithm != ALGORITHM or int(raw_iterations) < ITERATIONS
