"""Period arithmetic for renewals.

Pure functions only: no session, no clock of its own. Every caller passes the
moment it is working with so the same input always yields the same period.

Specification: Chapter 9 §9.3, Chapter 21 §21.2.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from nou.utils.money import allocate_proportional, apply_rate_bps
from nou.utils.time import add_months, utc_now

MAX_MONTHS = 12


def next_period_end(period_end: datetime | None, months: int, *, now: datetime | None = None) -> datetime:
    """Extend from the paid end when renewing early, otherwise from now."""
    moment = now or utc_now()
    base = period_end if period_end and period_end > moment else moment
    return add_months(base, months)


def period_bounds(start: datetime, months: int) -> tuple[datetime, datetime]:
    return start, add_months(start, months)


def is_due(period_end: datetime | None, *, now: datetime | None = None) -> bool:
    if period_end is None:
        return False
    return period_end <= (now or utc_now())


def within(period_end: datetime | None, *, days: int, now: datetime | None = None) -> bool:
    if period_end is None:
        return False
    moment = now or utc_now()
    return moment <= period_end <= moment + timedelta(days=days)


def remaining_days(period_end: datetime | None, *, now: datetime | None = None) -> int:
    if period_end is None:
        return 0
    delta = period_end - (now or utc_now())
    return max(0, delta.days)


def proration_minor(price_minor: int, *, days_used: int, days_in_period: int) -> int:
    """The unused part of a period, rounded to the cent."""
    if days_in_period <= 0:
        return 0
    used = max(0, min(days_used, days_in_period))
    unused = days_in_period - used
    return allocate_proportional(price_minor, [unused, used])[0]


def fee_minor(amount_minor: int, rate_bps: int) -> int:
    return apply_rate_bps(amount_minor, rate_bps)
