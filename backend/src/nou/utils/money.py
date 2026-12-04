"""KES money arithmetic in integer minor units.

There is no currency column and no floating point anywhere near money. Every
amount crossing the domain is an ``int`` of cents; formatting and parsing are
the only places a decimal point exists.

Specification: Chapter 21 §21.2, Chapter 9 §9.3.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Final, NewType

MinorUnits = NewType("MinorUnits", int)

MAX_AMOUNT_MINOR: Final = 100_000_000_00  # KES 100,000,000.00
_CENTS = Decimal("0.01")


class MoneyError(ValueError):
    """An amount is malformed, negative, or out of range."""


def parse_kes_to_minor(value: str | Decimal | int) -> int:
    """Parse ``"1,250.50"``, ``Decimal("1250.5")`` or int shillings.

    ``float`` is rejected: binary floating point must never enter a financial
    path. Strings may contain a leading ``KES`` and thousands separators.
    """
    if isinstance(value, bool):
        raise MoneyError("a boolean is not an amount")
    if isinstance(value, float):
        raise MoneyError("floats are forbidden; pass a string or Decimal")
    if isinstance(value, int):
        decimal_value = Decimal(value)
    else:
        cleaned = (
            str(value)
            .strip()
            .upper()
            .removeprefix("KES")
            .replace(",", "")
            .replace(" ", "")
        )
        if not cleaned:
            raise MoneyError("empty amount")
        try:
            decimal_value = Decimal(cleaned)
        except InvalidOperation as exc:
            raise MoneyError("not a valid amount") from exc

    if decimal_value < 0:
        raise MoneyError("amount must not be negative")
    if decimal_value.as_tuple().exponent < -2:
        raise MoneyError("amount has more than two decimal places")

    minor = int((decimal_value * 100).to_integral_value(rounding=ROUND_HALF_UP))
    if minor > MAX_AMOUNT_MINOR:
        raise MoneyError("amount exceeds the platform maximum")
    return minor


def format_kes(minor: int) -> str:
    """``125050`` → ``"KES 1,250.50"``. Never used for persistence."""
    if minor < 0:
        raise MoneyError("amount must not be negative")
    whole, cents = divmod(minor, 100)
    return f"KES {whole:,}.{cents:02d}"


def apply_rate_bps(amount_minor: int, rate_bps: int) -> int:
    """Apply a basis-point rate with half-up rounding at the cent."""
    if amount_minor < 0 or rate_bps < 0:
        raise MoneyError("amount and rate must not be negative")
    exact = (Decimal(amount_minor) * Decimal(rate_bps)) / Decimal(10_000)
    return int(exact.quantize(_CENTS, rounding=ROUND_HALF_UP))


def allocate_proportional(total_minor: int, weights: list[int]) -> list[int]:
    """Split an amount without losing or inventing a cent.

    Used for partial refunds and fee splits. The largest-remainder method keeps
    the sum exactly equal to ``total_minor``.
    """
    if total_minor < 0:
        raise MoneyError("total must not be negative")
    if not weights or any(weight < 0 for weight in weights):
        raise MoneyError("weights must be a non-empty list of non-negative ints")
    weight_total = sum(weights)
    if weight_total == 0:
        raise MoneyError("weights must not all be zero")

    exact = [Decimal(total_minor) * Decimal(weight) / Decimal(weight_total) for weight in weights]
    floors = [int(value) for value in exact]
    remainder = total_minor - sum(floors)
    order = sorted(
        range(len(weights)), key=lambda index: (exact[index] - floors[index]), reverse=True
    )
    for index in order[:remainder]:
        floors[index] += 1
    return floors
