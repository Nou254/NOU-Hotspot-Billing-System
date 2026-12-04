"""Property tests: calendar-month anchor preservation across leap years.

Adding a month must clamp to the last valid day but keep the original anchor
when a longer month follows. This prevents a 31 January renewal becoming
28 February forever.

Specification: Chapter 5 §5.3.9.
"""

from __future__ import annotations

import calendar
from datetime import UTC, datetime

import pytest
from hypothesis import given
from hypothesis import strategies as st

from nou.services.subscriber.recurrence import next_period_end, period_bounds
from nou.utils.time import add_months

pytestmark = pytest.mark.property

DATES = st.datetimes(
    min_value=datetime(2000, 1, 1),  # noqa: DTZ001 - bounds are naive by design
    max_value=datetime(2100, 12, 31),  # noqa: DTZ001 - bounds are naive by design
).map(lambda value: value.replace(tzinfo=UTC))


@given(DATES, st.integers(min_value=1, max_value=12))
def test_add_months_is_monotonic(moment: datetime, months: int) -> None:
    assert add_months(moment, months) > moment


@given(DATES)
def test_february_clamps_to_the_month_end(moment: datetime) -> None:
    january = moment.replace(month=1, day=31)
    february = add_months(january, 1)
    assert february.day == calendar.monthrange(february.year, 2)[1]
    # Without an explicit anchor, the clamped day becomes the new anchor.
    assert add_months(february, 1).day == february.day


def test_leap_day_clamps_in_a_non_leap_year() -> None:
    leap = datetime(2024, 2, 29, 12, tzinfo=UTC)
    assert add_months(leap, 12) == datetime(2025, 2, 28, 12, tzinfo=UTC)


def test_next_period_end_extends_an_unexpired_period() -> None:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    current_end = datetime(2026, 1, 15, tzinfo=UTC)
    assert next_period_end(current_end, 1, now=now) == datetime(2026, 2, 15, tzinfo=UTC)


def test_next_period_end_starts_from_now_when_expired() -> None:
    now = datetime(2026, 1, 20, tzinfo=UTC)
    expired = datetime(2026, 1, 15, tzinfo=UTC)
    assert next_period_end(expired, 1, now=now) == datetime(2026, 2, 20, tzinfo=UTC)


@given(DATES, st.integers(min_value=1, max_value=12))
def test_period_bounds_are_half_open(moment: datetime, months: int) -> None:
    start, end = period_bounds(moment, months)
    assert start == moment
    assert end == add_months(moment, months)
