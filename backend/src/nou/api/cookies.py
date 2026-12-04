"""Session cookie policy.

The browser session is an httpOnly cookie whose lifetime is exactly the JWT
lifetime. Logout clears the same path and attributes so no stale credential
survives. ``Secure`` is mandatory outside local/test.

Specification: Chapter 22 §22.4.4, Chapter 23 §23.5.
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import Response

from nou.config import Environment, get_settings

SESSION_COOKIE_NAME = "nou_session"


def _secure() -> bool:
    settings = get_settings()
    if settings.environment in {Environment.LOCAL, Environment.TEST}:
        return False
    return settings.cookie_secure


def _domain() -> str | None:
    settings = get_settings()
    if settings.environment in {Environment.LOCAL, Environment.TEST}:
        return None
    return settings.cookie_domain or None


def set_session_cookie(
    response: Response, token: str, expires_at: datetime
) -> None:
    """Attach the access token with an expiry matching the token itself."""
    settings = get_settings()
    expires_at = expires_at.astimezone(UTC)
    remaining = max(1, int((expires_at - datetime.now(UTC)).total_seconds()))
    response.set_cookie(
        SESSION_COOKIE_NAME,
        token,
        max_age=remaining,
        expires=expires_at,
        path="/",
        domain=_domain(),
        httponly=True,
        secure=_secure(),
        samesite=settings.session_cookie_samesite,
    )


def clear_session_cookie(response: Response) -> None:
    """Expire the session cookie with the attributes used when it was set."""
    response.set_cookie(
        SESSION_COOKIE_NAME,
        "",
        max_age=0,
        expires=datetime(1970, 1, 1, tzinfo=UTC),
        path="/",
        domain=_domain(),
        httponly=True,
        secure=_secure(),
        samesite=get_settings().session_cookie_samesite,
    )
