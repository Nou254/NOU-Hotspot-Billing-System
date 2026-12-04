"""Authentication: ISP staff, N.O.U. staff and subscriber OTP.

Sessions live in Redis under ``nou:session:<jti>``. Logging out writes a
revocation key that the middleware checks, so a token cannot outlive the
session record (Chapter 22 §22.4.5).
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from nou.config import get_settings
from nou.core.database import get_engine
from nou.core.errors import ErrorCode, NouError
from nou.core.redis import REVOCATION_PREFIX, SESSION_PREFIX, get_redis
from nou.core.security.jwt import TokenKind, encode_token
from nou.core.security.otp import OtpResult, request_otp, verify_otp
from nou.core.security.passwords import verify_password
from nou.utils.phone import normalise_phone
from nou.utils.time import utc_now


@dataclass(frozen=True, slots=True)
class IssuedSession:
    token: str
    session_id: str
    expires_at: datetime
    subject: str
    role: str
    kind: TokenKind


async def _store_session(
    *, session_id: str, claims: dict[str, Any], ttl_seconds: int
) -> None:
    await get_redis().set(
        f"{SESSION_PREFIX}:{session_id}",
        json.dumps(claims, separators=(",", ":")),
        ex=ttl_seconds,
    )


def _issue(
    *,
    subject: str,
    kind: TokenKind,
    tenant: str | None,
    role: str,
    mfa_verified: bool,
) -> tuple[str, str, datetime]:
    settings = get_settings()
    session_id = uuid.uuid4().hex
    ttl = (
        settings.jwt_subscriber_ttl_seconds
        if kind is TokenKind.SUBSCRIBER
        else settings.jwt_staff_ttl_seconds
    )
    token = encode_token(
        subject=subject,
        kind=kind,
        session_id=session_id,
        tenant_id=tenant,
        role=role,
        mfa_verified=mfa_verified,
        ttl_seconds=ttl,
    )
    return token, session_id, utc_now() + timedelta(seconds=ttl)


async def login_isp_staff(
    tenant_id: uuid.UUID, tenant_slug: str, email: str, password: str
) -> IssuedSession:
    factory = async_sessionmaker(bind=get_engine(), expire_on_commit=False)
    async with factory() as session:
        async with session.begin():
            await session.execute(
                text(f'SET LOCAL search_path TO "tenant_{tenant_id.hex}", public')
            )
            row = (
                await session.execute(
                    text(
                        "SELECT id, email, name, role, password_hash, is_active "
                        "FROM users WHERE lower(email) = lower(:email)"
                    ),
                    {"email": email},
                )
            ).mappings().first()
            if row is None or not row["is_active"] or not verify_password(
                password, row["password_hash"]
            ):
                # Same error for unknown user and wrong password.
                raise NouError(ErrorCode.UNAUTHENTICATED, detail="Invalid email or password.")
            await session.execute(
                text("UPDATE users SET last_login_at = now() WHERE id = :id"),
                {"id": row["id"]},
            )

    token, session_id, expires_at = _issue(
        subject=str(row["id"]),
        kind=TokenKind.STAFF,
        tenant=tenant_slug,
        role=str(row["role"]),
        mfa_verified=False,
    )
    await _store_session(
        session_id=session_id,
        claims={
            "sub": str(row["id"]),
            "kind": "staff",
            "tenant_id": tenant_slug,
            "role": row["role"],
            "name": row["name"],
            "email": row["email"],
        },
        ttl_seconds=int((expires_at - utc_now()).total_seconds()),
    )
    return IssuedSession(token, session_id, expires_at, str(row["id"]), str(row["role"]), TokenKind.STAFF)


async def login_nou_staff(email: str, password: str, *, mfa_code: str | None = None) -> IssuedSession:
    factory = async_sessionmaker(bind=get_engine(), expire_on_commit=False)
    async with factory() as session:
        async with session.begin():
            row = (
                await session.execute(
                    text(
                        "SELECT id, email, name, role, password_hash, is_active, mfa_enrolled "
                        "FROM public.nou_staff WHERE lower(email) = lower(:email)"
                    ),
                    {"email": email},
                )
            ).mappings().first()
            if row is None or not row["is_active"] or not verify_password(
                password, row["password_hash"]
            ):
                raise NouError(ErrorCode.UNAUTHENTICATED, detail="Invalid email or password.")
            if row["mfa_enrolled"] and not mfa_code:
                raise NouError(ErrorCode.MFA_REQUIRED)
            await session.execute(
                text("UPDATE public.nou_staff SET last_login_at = now() WHERE id = :id"),
                {"id": row["id"]},
            )

    token, session_id, expires_at = _issue(
        subject=str(row["id"]),
        kind=TokenKind.SUPERADMIN,
        tenant=None,
        role=str(row["role"]),
        mfa_verified=bool(mfa_code),
    )
    await _store_session(
        session_id=session_id,
        claims={
            "sub": str(row["id"]),
            "kind": "superadmin",
            "tenant_id": None,
            "role": row["role"],
            "name": row["name"],
            "email": row["email"],
        },
        ttl_seconds=int((expires_at - utc_now()).total_seconds()),
    )
    return IssuedSession(
        token, session_id, expires_at, str(row["id"]), str(row["role"]), TokenKind.SUPERADMIN
    )


async def request_subscriber_code(
    tenant_id: uuid.UUID, tenant_slug: str, phone: str
) -> dict[str, Any]:
    from nou.core.security.otp import normalise_phone as normalise

    msisdn = normalise_phone(phone)
    issue = await request_otp(get_redis(), tenant_id=tenant_slug, phone=msisdn)
    if issue.result is OtpResult.RATE_LIMITED:
        raise NouError(
            ErrorCode.OTP_RATE_LIMITED,
            detail="Please wait before requesting another code.",
            headers={"Retry-After": str(issue.retry_after_seconds)},
        )
    if issue.code:
        # Local verification: the code is mirrored to the API log and the mock
        # SMS inbox, never returned to the caller in production.
        import logging

        logging.getLogger(__name__).info(
            "otp issued", extra={"tenant": tenant_slug, "phone": msisdn[-4:]}
        )
        from nou.services.notifications import _mirror_to_mock_inbox

        await _mirror_to_mock_inbox(
            {"tenant_id": str(tenant_id), "to": msisdn, "body": f"Your code is {issue.code}", "template": "otp"}
        )
    return {"sent": True, "expires_in": get_settings().otp_expiry_seconds}


async def login_subscriber(
    tenant_id: uuid.UUID, tenant_slug: str, phone: str, code: str
) -> IssuedSession:
    from nou.core.security.otp import normalise_phone as normalise

    msisdn = normalise(phone)
    result = await verify_otp(get_redis(), tenant_id=tenant_slug, phone=msisdn, code=code)
    if result is OtpResult.EXPIRED:
        raise NouError(ErrorCode.OTP_EXPIRED)
    if result is OtpResult.ATTEMPTS_EXHAUSTED:
        raise NouError(ErrorCode.OTP_RATE_LIMITED, detail="Too many incorrect codes. Request a new one.")
    if result is not OtpResult.VERIFIED:
        raise NouError(ErrorCode.OTP_INVALID)

    factory = async_sessionmaker(bind=get_engine(), expire_on_commit=False)
    async with factory() as session:
        async with session.begin():
            await session.execute(
                text(f'SET LOCAL search_path TO "tenant_{tenant_id.hex}", public')
            )
            row = (
                await session.execute(
                    text("SELECT id, name FROM subscribers WHERE msisdn = :msisdn"),
                    {"msisdn": msisdn},
                )
            ).mappings().first()
            if row is None:
                raise NouError(ErrorCode.NOT_FOUND, detail="No account for this number.")
            await session.execute(
                text("UPDATE subscribers SET last_seen_at = now() WHERE id = :id"),
                {"id": row["id"]},
            )

    token, session_id, expires_at = _issue(
        subject=str(row["id"]),
        kind=TokenKind.SUBSCRIBER,
        tenant=tenant_slug,
        role="subscriber",
        mfa_verified=True,
    )
    await _store_session(
        session_id=session_id,
        claims={"sub": str(row["id"]), "kind": "subscriber", "tenant_id": tenant_slug},
        ttl_seconds=int((expires_at - utc_now()).total_seconds()),
    )
    return IssuedSession(
        token, session_id, expires_at, str(row["id"]), "subscriber", TokenKind.SUBSCRIBER
    )


async def login_subscriber_password(
    tenant_id: uuid.UUID, tenant_slug: str, phone: str, password: str
) -> IssuedSession:
    """Password login for a portal account that has opted out of OTP-only access."""
    msisdn = normalise_phone(phone)
    factory = async_sessionmaker(bind=get_engine(), expire_on_commit=False)
    async with factory() as session:
        async with session.begin():
            await session.execute(
                text(f'SET LOCAL search_path TO "tenant_{tenant_id.hex}", public')
            )
            row = (
                await session.execute(
                    text(
                        "SELECT id, name, portal_password_hash FROM subscribers "
                        "WHERE msisdn = :msisdn"
                    ),
                    {"msisdn": msisdn},
                )
            ).mappings().first()
            if row is None or not row["portal_password_hash"] or not verify_password(
                password, str(row["portal_password_hash"])
            ):
                raise NouError(ErrorCode.UNAUTHENTICATED, detail="Invalid phone or password.")
            await session.execute(
                text("UPDATE subscribers SET last_seen_at = now() WHERE id = :id"),
                {"id": row["id"]},
            )

    token, session_id, expires_at = _issue(
        subject=str(row["id"]),
        kind=TokenKind.SUBSCRIBER,
        tenant=tenant_slug,
        role="subscriber",
        mfa_verified=True,
    )
    await _store_session(
        session_id=session_id,
        claims={"sub": str(row["id"]), "kind": "subscriber", "tenant_id": tenant_slug},
        ttl_seconds=int((expires_at - utc_now()).total_seconds()),
    )
    return IssuedSession(
        token, session_id, expires_at, str(row["id"]), "subscriber", TokenKind.SUBSCRIBER
    )


async def logout(session_id: str) -> None:
    await get_redis().delete(f"{SESSION_PREFIX}:{session_id}")
    await get_redis().set(f"{REVOCATION_PREFIX}:{session_id}", "1", ex=86_400)


async def session_count() -> int:
    redis = get_redis()
    count = 0
    async for _key in redis.scan_iter(match=f"{SESSION_PREFIX}:*"):
        count += 1
    return count
