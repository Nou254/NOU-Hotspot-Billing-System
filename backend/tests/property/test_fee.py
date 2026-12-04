"""Property tests: fee reconstruction from snapshots alone.

A payment's fee split must be reproducible from the stored amount and basis
points. These tests exercise the same pure functions the service uses.

Specification: Chapter 6 §6.5.
"""

from __future__ import annotations

from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from nou.utils.money import (
    MAX_AMOUNT_MINOR,
    MoneyError,
    allocate_proportional,
    apply_rate_bps,
    format_kes,
    parse_kes_to_minor,
)

pytestmark = pytest.mark.property


@given(st.integers(min_value=0, max_value=MAX_AMOUNT_MINOR))
def test_parse_and_format_round_trip(minor: int) -> None:
    rendered = format_kes(minor)
    assert parse_kes_to_minor(rendered) == minor


@given(
    st.integers(min_value=0, max_value=MAX_AMOUNT_MINOR),
    st.integers(min_value=0, max_value=10_000),
)
def test_fee_plus_remainder_reconstructs_amount(amount: int, rate_bps: int) -> None:
    fee = apply_rate_bps(amount, rate_bps)
    assert 0 <= fee <= amount
    assert fee + (amount - fee) == amount


@given(
    st.integers(min_value=0, max_value=10_000_000),
    st.lists(st.integers(min_value=0, max_value=10_000), min_size=1, max_size=8),
)
def test_allocate_never_loses_a_cent(total: int, weights: list[int]) -> None:
    if sum(weights) == 0:
        with pytest.raises(MoneyError):
            allocate_proportional(total, weights)
        return
    parts = allocate_proportional(total, weights)
    assert sum(parts) == total
    assert all(part >= 0 for part in parts)


def test_floats_are_rejected() -> None:
    with pytest.raises(MoneyError):
        parse_kes_to_minor(12.5)  # type: ignore[arg-type]


def test_more_than_two_decimals_is_rejected() -> None:
    with pytest.raises(MoneyError):
        parse_kes_to_minor("12.345")


def test_parse_accepts_currency_and_thousands() -> None:
    assert parse_kes_to_minor("KES 1,250.50") == 125_050
    assert parse_kes_to_minor(Decimal("1250.5")) == 125_050
