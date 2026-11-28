"""Subscriber OTP: issue, rate limit, verify, expire.

Policy (Chapter 18 §18.2.3, Chapter 23 §23.5.2):
- 6 digits, 5-minute expiry, 3 verification attempts per code.
- One request per 60 seconds per phone, 10 requests per phone per 24 hours.
- Codes are stored hashed; the plaintext exists only in the SMS.

Specification: Chapter 22 §22.7 (``auth_otp`` bucket), Chapter 23.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass
from enum import StrEnum

from redis.asyncio import Redis

from nou.config import get_settings
from nou.core.redis import OTP_PREFIX

_CODE_TTL_GRACE_SECONDS = 60


class OtpResult(StrEnum):
    SENT = "sent"
    RATE_LIMITED = "rate_limited"
    EXPIRED = "expired"
    INVALID = "invalid"
    ATTEMPTS_EXHAUSTED = "attempts_exhausted"
    VERIFIED = "verified"


@dataclass(frozen=True, slots=True)
class OtpIssue:
    result: OtpResult
    code: str | None  # returned only so the SMS adapter can send it
    retry_after_seconds: int = 0


def _code_key(tenant_id: str, phone: str) -> str:
    return f"{OTP_PREFIX}:code:{tenant_id}:{phone}"


def _cooldown_key(tenant_id: str, phone: str) -> str:
    return f"{OTP_PREFIX}:cooldown:{tenant_id}:{phone}"


def _daily_key(tenant_id: str, phone: str) -> str:
    day = time.strftime("%Y%m%d", time.gmtime())
    return f"{OTP_PREFIX}:daily:{tenant_id}:{phone}:{day}"


def _hash_code(tenant_id: str, phone: str, code: str) -> str:
    pepper = get_settings().secret_key.encode()
    return hmac.new(pepper, f"{tenant_id}:{phone}:{code}".encode(), hashlib.sha256).hexdigest()


def normalise_phone(phone: str) -> str:
    """Normalise a Kenyan number to ``+2547XXXXXXXX``.

    Validation lives in ``nou.utils.phone``; this function is deliberately
    total so Redis keys cannot be poisoned by caller input.
    """
    digits = "".join(ch for ch in phone if ch.isdigit())
    if digits.startswith("254") and len(digits) == 12:
        return f"+{digits}"
    if digits.startswith("0") and len(digits) == 10:
        return f"+254{digits[1:]}"
    if digits.startswith("7") and len(digits) == 9:
        return f"+254{digits}"
    return f"+{digits}"


async def request_otp(redis: Redis, *, tenant_id: str, phone: str) -> OtpIssue:
    """Issue an OTP if the rate limits allow it."""
    settings = get_settings()
    phone = normalise_phone(phone)
    cooldown_key = _cooldown_key(tenant_id, phone)
    daily_key = _daily_key(tenant_id, phone)

    if await redis.exists(cooldown_key):
        ttl = await redis.ttl(cooldown_key)
        return OtpIssue(OtpResult.RATE_LIMITED, None, max(ttl, 1))

    daily_count = int(await redis.get(daily_key) or 0)
    if daily_count >= settings.otp_daily_cap:
        return OtpIssue(OtpResult.RATE_LIMITED, None, 3600)

    code = f"{secrets.randbelow(10**6):06d}"
    payload = json.dumps(
        {
            "hash": _hash_code(tenant_id, phone, code),
            "attempts": 0,
            "issued_at": int(time.time()),
        }
    )
    async with redis.pipeline(transaction=True) as pipe:
        pipe.set(_code_key(tenant_id, phone), payload, ex=settings.otp_expiry_seconds)
        pipe.set(cooldown_key, "1", ex=settings.otp_request_cooldown_seconds)
        pipe.incr(daily_key)
        if daily_count == 0:
            pipe.expire(daily_key, 86_400)
        await pipe.execute()

    return OtpIssue(OtpResult.SENT, code)


async def verify_otp(redis: Redis, *, tenant_id: str, phone: str, code: str) -> OtpResult:
    """Verify an OTP, consuming it on success."""
    settings = get_settings()
    phone = normalise_phone(phone)
    key = _code_key(tenant_id, phone)
    raw = await redis.get(key)
    if raw is None:
        return OtpResult.EXPIRED

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        await redis.delete(key)
        return OtpResult.INVALID

    attempts = int(payload.get("attempts", 0))
    if attempts >= settings.otp_max_attempts:
        await redis.delete(key)
        return OtpResult.ATTEMPTS_EXHAUSTED

    supplied = code.strip().replace(" ", "")
    if not hmac.compare_digest(str(payload.get("hash", "")), _hash_code(tenant_id, phone, supplied)):
        payload["attempts"] = attempts + 1
        remaining_ttl = await redis.ttl(key)
        await redis.set(
            key,
            json.dumps(payload),
            ex=max(remaining_ttl, 1) if remaining_ttl > 0 else _CODE_TTL_GRACE_SECONDS,
        )
        return (
            OtpResult.ATTEMPTS_EXHAUSTED
            if attempts + 1 >= settings.otp_max_attempts
            else OtpResult.INVALID
        )

    await redis.delete(key)
    return OtpResult.VERIFIED
