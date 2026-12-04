"""Kenyan MSISDN normalisation and validation."""

from __future__ import annotations

import re
from typing import Final

_KENYAN: Final = re.compile(r"^\+254(7\d{8}|1\d{8})$")


class PhoneError(ValueError):
    """The value is not a Kenyan mobile number."""


#: Historical alias kept for callers that import ``InvalidPhone``.
InvalidPhone = PhoneError


def normalise_kenyan_msisdn(value: str) -> str:
    """Return ``+2547XXXXXXXX`` or raise :class:`PhoneError`.

    Accepts ``0712…``, ``712…``, ``254712…``, ``+254 712 …`` and spaced or
    dashed variants. Never guesses a country.
    """
    digits = re.sub(r"[^\d+]", "", value.strip())
    if digits.startswith("+254"):
        candidate = digits
    elif digits.startswith("254") and len(digits) == 12:
        candidate = f"+{digits}"
    elif digits.startswith("0") and len(digits) == 10:
        candidate = f"+254{digits[1:]}"
    elif digits.startswith(("7", "1")) and len(digits) == 9:
        candidate = f"+254{digits}"
    else:
        raise PhoneError("not a Kenyan mobile number")
    if not _KENYAN.match(candidate):
        raise PhoneError("not a Kenyan mobile number")
    return candidate


def is_valid_kenyan_msisdn(value: str) -> bool:
    """``True`` when the value normalises to a Kenyan mobile number."""
    try:
        normalise_kenyan_msisdn(value)
    except PhoneError:
        return False
    return True


def msisdn_without_plus(value: str) -> str:
    """``+254712345678`` → ``254712345678`` for provider payloads."""
    return normalise_kenyan_msisdn(value).removeprefix("+")


def mask_msisdn(value: str) -> str:
    """``+254712345678`` → ``+2547•••5678`` for UI and logs."""
    normalised = normalise_kenyan_msisdn(value)
    return f"{normalised[:5]}•••{normalised[-4:]}"


# Aliases used by the service layer and existing imports.
normalise_phone = normalise_kenyan_msisdn
mask_phone = mask_msisdn
