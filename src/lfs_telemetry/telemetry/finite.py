"""A value of a snapshot, a file or a table as a number, or none at all."""

from __future__ import annotations

import math
from numbers import Real

__all__ = ["finite", "positive"]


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
