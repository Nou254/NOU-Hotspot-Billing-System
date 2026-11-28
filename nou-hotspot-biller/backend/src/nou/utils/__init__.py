"""Shared value helpers: money, identifiers, phone numbers, time.

Specification: Chapter 21 §21.2, Chapter 18 §18.2, system requirements §2.4.
"""

from __future__ import annotations

from nou.utils.ids import is_valid_id, new_id, parse_id, uuid7
from nou.utils.money import (
    MAX_AMOUNT_MINOR,
    MoneyError,
    allocate_proportional,
    apply_rate_bps,
    format_kes,
    parse_kes_to_minor,
)
from nou.utils.phone import (
    PhoneError,
    is_valid_kenyan_msisdn,
    mask_msisdn,
    msisdn_without_plus,
    normalise_kenyan_msisdn,
)
from nou.utils.time import (
    NAIROBI,
    add_months,
    billing_period,
    from_epoch_seconds,
    grace_deadline,
    is_expired,
    to_nairobi,
    utc_now,
)

__all__ = [
    "MAX_AMOUNT_MINOR",
    "NAIROBI",
    "MoneyError",
    "PhoneError",
    "add_months",
    "allocate_proportional",
    "apply_rate_bps",
    "billing_period",
    "format_kes",
    "from_epoch_seconds",
    "grace_deadline",
    "is_expired",
    "is_valid_id",
    "is_valid_kenyan_msisdn",
    "mask_msisdn",
    "msisdn_without_plus",
    "new_id",
    "normalise_kenyan_msisdn",
    "parse_id",
    "parse_kes_to_minor",
    "to_nairobi",
    "utc_now",
    "uuid7",
]
