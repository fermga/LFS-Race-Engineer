"""A value of a snapshot, a file or a table as a number, and a number with its sign as text."""

from __future__ import annotations

import math
from numbers import Real

__all__ = ["MINUS", "finite", "positive", "signed"]

#: The minus sign of a figure: U+2212, as wide as "+" in the fonts of the
#: application (the hyphen is narrower, and the digits would jump).
MINUS = "\u2212"


def finite(value: object) -> float | None:
    """*value* as a finite float, or ``None``. A flag is not a number, and a text neither."""
    if isinstance(value, bool) or not isinstance(value, (float, int, Real)):
        return None
    try:
        number = float(value)
    except OverflowError:  # an integer with more digits than a float can hold
        return None
    return number if math.isfinite(number) else None


def positive(value: object) -> float | None:
    """:func:`finite`, for what can be neither zero nor less, such as the time of a lap."""
    number = finite(value)
    return number if number is not None and number > 0.0 else None


def signed(value: float, digits: int, *, zero: str = "+") -> str:
    """*value* with *digits* decimals and always a sign.

    *zero* is the one of what reads as nothing at all, such as -0.004 with
    two decimals.
    """
    text = f"{abs(value):.{digits}f}"
    if float(text) == 0.0:
        return zero + text
    return (MINUS if value < 0.0 else "+") + text
