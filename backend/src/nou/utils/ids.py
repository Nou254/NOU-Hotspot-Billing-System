"""Time-ordered, prefixed identifiers.

UUIDv7 keeps index locality without exposing sequence counts. Public IDs carry a
type prefix (``sub_``, ``pay_``) so a leaked identifier cannot be mistaken for a
different resource; the prefix is presentation, never authorisation.

Specification: system requirements §2.2, Chapter 21 §21.1.
"""

from __future__ import annotations

import os
import time
import uuid
from typing import Final

PREFIXES: Final[frozenset[str]] = frozenset(
    {
        "tnt",  # tenant
        "usr",  # ISP staff user
        "sub",  # subscriber
        "sbm",  # subscription
        "pay",  # payment
        "inv",  # platform invoice
        "pkg",  # package version purchase context
        "rt",  # router
        "cmd",  # provisioning command
        "vch",  # voucher
        "dsp",  # dispute
        "imp",  # impersonation session
        "nid",  # notification
        "rpt",  # report
    }
)


def uuid7() -> uuid.UUID:
    """RFC 9562 UUIDv7: 48-bit Unix milliseconds + version + random."""
    timestamp_ms = int(time.time() * 1000) & ((1 << 48) - 1)
    random_bits = int.from_bytes(os.urandom(10), "big")
    value = timestamp_ms << 80
    value |= 0x7 << 76  # version 7
    value |= (random_bits >> 62 & 0xFFF) << 64  # 12 random bits
    value |= 0b10 << 62  # RFC variant
    value |= random_bits & ((1 << 62) - 1)
    return uuid.UUID(int=value)


def new_id(prefix: str) -> str:
    """``new_id("sub")`` → ``sub_0192f...``."""
    if prefix not in PREFIXES:
        raise ValueError(f"unknown id prefix: {prefix}")
    return f"{prefix}_{uuid7().hex}"


def parse_id(value: str, *, expected_prefix: str | None = None) -> uuid.UUID:
    """Validate a prefixed ID and return its UUID. Never trusts the prefix alone."""
    if "_" not in value:
        raise ValueError("identifier is missing its type prefix")
    prefix, raw = value.split("_", 1)
    if expected_prefix is not None and prefix != expected_prefix:
        raise ValueError("identifier has the wrong type prefix")
    if prefix not in PREFIXES or len(raw) != 32:
        raise ValueError("malformed identifier")
    return uuid.UUID(raw)


def is_valid_id(value: str, *, expected_prefix: str | None = None) -> bool:
    try:
        parse_id(value, expected_prefix=expected_prefix)
    except (ValueError, AttributeError):
        return False
    return True
