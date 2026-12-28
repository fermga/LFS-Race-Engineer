"""One way to read a number of a snapshot, a file or a table."""

from __future__ import annotations

import math

import numpy as np
import pytest

from lfs_telemetry.telemetry.finite import finite, positive


@pytest.mark.parametrize(
    ("value", "number"),
    [
        (7, 7.0),
        (-1.5, -1.5),
        (0, 0.0),
        (np.float32(0.5), 0.5),
        (np.int64(3), 3.0),
        (None, None),
        (math.nan, None),
        (-math.inf, None),
        (10**400, None),
        ("3", None),
        ([3], None),
        # A flag is not a one, whoever says it.
        (True, None),
        (np.True_, None),
    ],
)
def test_a_number_is_a_finite_float_or_nothing(value, number):
    read = finite(value)
    assert read == number and (read is None or type(read) is float)


def test_a_positive_number_leaves_zero_out_too():
    assert positive(0.001) == 0.001
    assert [positive(value) for value in (0, -1.0, math.nan, True, None)] == [None] * 5
