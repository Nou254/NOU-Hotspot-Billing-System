"""TOTP MFA (RFC 6238) and single-use backup codes.

Mandatory for N.O.U. staff, optional for ISP staff. TOTP is implemented here
with the standard library and ``cryptography`` so the dependency surface stays
small; it is compatible with every authenticator app.

Specification: Chapter 22 §22.4.2, Chapter 23 §23.5.3.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time
from dataclasses import dataclass

_DIGITS = 6
_STEP_SECONDS = 30
_BACKUP_CODE_COUNT = 10


def generate_secret(*, bytes_length: int = 20) -> str:
    """Generate a base32 secret (160 bits, the RFC 4226 recommendation)."""
    return base64.b32encode(secrets.token_bytes(bytes_length)).decode("ascii").rstrip("=")


def _normalise_secret(secret: str) -> bytes:
    padded = secret.upper() + "=" * (-len(secret) % 8)
    return base64.b32decode(padded, casefold=True)


def _hotp(secret: bytes, counter: int, digits: int = _DIGITS) -> str:
    message = struct.pack(">Q", counter)
    digest = hmac.new(secret, message, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    truncated = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(truncated % (10**digits)).zfill(digits)


def totp(secret: str, *, at: int | None = None, step: int = _STEP_SECONDS) -> str:
    """The current code for a secret."""
    counter = int((at if at is not None else time.time()) // step)
    return _hotp(_normalise_secret(secret), counter)


def verify_totp(
    secret: str,
    code: str,
    *,
    at: int | None = None,
    step: int = _STEP_SECONDS,
    window: int = 1,
) -> bool:
    """Verify a code, allowing one step of clock drift in each direction."""
    candidate = code.strip().replace(" ", "")
    if not candidate.isdigit() or len(candidate) != _DIGITS:
        return False
    now = int((at if at is not None else time.time()) // step)
    valid = False
    for offset in range(-window, window + 1):
        if hmac.compare_digest(_hotp(_normalise_secret(secret), now + offset), candidate):
            valid = True
    return valid


def provisioning_uri(secret: str, *, account: str, issuer: str) -> str:
    """otpauth:// URI for the QR code shown during MFA enrolment."""
    from urllib.parse import quote

    label = quote(f"{issuer}:{account}")
    return (
        f"otpauth://totp/{label}?secret={secret}"
        f"&issuer={quote(issuer)}&algorithm=SHA1&digits={_DIGITS}&period={_STEP_SECONDS}"
    )


@dataclass(frozen=True, slots=True)
class BackupCodes:
    """Plaintext codes are returned once; only hashes are stored."""

    plaintext: tuple[str, ...]
    hashes: tuple[str, ...]


def generate_backup_codes(*, pepper: str, count: int = _BACKUP_CODE_COUNT) -> BackupCodes:
    codes = tuple(f"{secrets.randbelow(10**8):08d}" for _ in range(count))
    digests = tuple(
        hashlib.sha256(f"{pepper}:{code}".encode()).hexdigest() for code in codes
    )
    return BackupCodes(plaintext=codes, hashes=digests)


def verify_backup_code(code: str, hashes: tuple[str, ...], *, pepper: str) -> int | None:
    """Return the index of the matching unused code, or ``None``.

    The caller removes the matched hash from the stored set — backup codes are
    single-use.
    """
    digest = hashlib.sha256(f"{pepper}:{code.strip()}".encode()).hexdigest()
    for index, stored in enumerate(hashes):
        if hmac.compare_digest(stored, digest):
            return index
    return None
