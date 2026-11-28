"""Time handling: UTC storage, Africa/Nairobi presentation.

Instants are stored as ``timestamptz`` in UTC. Billing periods and calendar
boundaries are computed in the tenant's configured timezone. Never use naive
datetimes and never rely on the server's local timezone.

Specification: system requirements §2.4, Chapter 10 §10.3.
"""

from __future__ import annotations

import calendar
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

NAIROBI: ZoneInfo = ZoneInfo("Africa/Nairobi")


def utc_now() -> datetime:
    return datetime.now(UTC)


def to_nairobi(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("naive datetimes are forbidden; attach UTC first")
    return value.astimezone(NAIROBI)


def start_of_day_utc(day: date, *, timezone: ZoneInfo = NAIROBI) -> datetime:
    local_midnight = datetime(day.year, day.month, day.day, tzinfo=timezone)
    return local_midnight.astimezone(UTC)


def add_months(moment: datetime, months: int) -> datetime:
    """Calendar-aware month addition, clamping to the last valid day."""
    if moment.tzinfo is None:
        raise ValueError("naive datetimes are forbidden")
    if months < 0:
        raise ValueError("months must not be negative")
    month_index = moment.month - 1 + months
    year = moment.year + month_index // 12
    month = month_index % 12 + 1
    day = min(moment.day, calendar.monthrange(year, month)[1])
    return moment.replace(year=year, month=month, day=day)


def billing_period(start: datetime, months: int = 1) -> tuple[datetime, datetime]:
    """``[start, end)`` for a package period."""
    if months < 1:
        raise ValueError("a billing period must be at least one month")
    return start, add_months(start, months)


def days_between(start: datetime, end: datetime) -> int:
    return max(0, (end - start).days)


def epoch_seconds(value: datetime) -> int:
    if value.tzinfo is None:
        raise ValueError("naive datetimes are forbidden")
    return int(value.timestamp())


def from_epoch_seconds(value: int) -> datetime:
    return datetime.fromtimestamp(value, tz=UTC)


def is_expired(expires_at: datetime, *, now: datetime | None = None) -> bool:
    return (now or utc_now()) >= expires_at


def grace_deadline(expires_at: datetime, grace_hours: int) -> datetime:
    if grace_hours < 0:
        raise ValueError("grace hours must not be negative")
    return expires_at + timedelta(hours=grace_hours)
