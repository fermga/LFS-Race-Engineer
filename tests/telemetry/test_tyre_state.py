"""The state of a tyre: one definition for the overlay and for Studio.

The cases are tyre rows of real captures (see ``tests.studio._live_fixtures``
for where each was taken) and the thresholds measured on LFS 0.8D.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from lfs_telemetry.telemetry import tyre_state
from lfs_telemetry.telemetry.tyre_state import classify, grip_in_hand, state_of

KMH = 1.0 / 3.6


def _events(fraction, ratio, tan_slip, *, load=3000.0, touching=True, speed=30.0) -> str:
    lock, spin, slide = classify(fraction, ratio, tan_slip, load, touching, speed)
    return " ".join(
        name for name, on in (("lock", lock), ("spin", spin), ("slide", slide)) if bool(on)
    )


@pytest.mark.parametrize(
    ("what", "fraction", "ratio", "tan_slip", "speed", "expected"),
    [
        ("full throttle on a straight", 0.196, 0.0147, 0.0015, 126 * KMH, ""),
        ("threshold braking, the wheel still turning", 0.741, -0.0583, 0.0, 139 * KMH, ""),
        ("corner exit at the peak of the tyre", 1.0, 0.0725, 0.1002, 75 * KMH, ""),
        (
            "a corner at 8 degrees, the patch all sliding",
            1.0,
            0.0,
            math.tan(math.radians(8)),
            30.0,
            "",
        ),
        ("front wheel locked", 1.0, -0.9637, 0.0253, 111 * KMH, "lock"),
        ("braking a little too hard: 11 % of slip", 1.0, -0.11, 0.0, 30.0, "lock"),
        ("wheelspin off the grid", 1.0, 5.7106, -0.0054, 11 * KMH, "spin"),
        ("wheelspin with the car stopped", 1.0, 3.0, 0.0, 0.0, "spin"),
        ("the tail steps out: 15 degrees", 1.0, 0.0, math.tan(math.radians(15)), 30.0, "slide"),
        ("full throttle with the front washing out", 1.0, 0.1125, 0.6384, 82 * KMH, "spin slide"),
        ("trail braking past the limit, mostly sideways", 1.0, -0.06, 0.25, 30.0, "slide"),
        ("braking and turning, neither past its own peak", 1.0, -0.09, 0.13, 30.0, "lock"),
    ],
)
def test_what_a_tyre_past_its_limit_is_doing(what, fraction, ratio, tan_slip, speed, expected):
    assert _events(fraction, ratio, tan_slip, speed=speed) == expected, what


def test_a_tyre_at_its_peak_is_not_an_event():
    """A fast lap is driven there: a light that is always on says nothing."""
    peak_ratio, peak_tan = tyre_state.PEAK_SLIP_RATIO, tyre_state.PEAK_TAN_SLIP
    for ratio, tan_slip in ((peak_ratio, 0.0), (-peak_ratio, 0.0), (0.0, peak_tan), (0.05, 0.10)):
        assert _events(1.0, ratio, tan_slip) == ""
    # Half as much again as the peak is where it starts.
    assert _events(1.0, -1.49 * peak_ratio, 0.0) == ""
    assert _events(1.0, -1.51 * peak_ratio, 0.0) == "lock"
    assert _events(1.0, 0.0, 1.49 * peak_tan) == ""
    assert _events(1.0, 0.0, 1.51 * peak_tan) == "slide"


def test_the_patch_must_slide_whole():
    """A big slip ratio with grip left is a number at low speed, not a slide."""
    assert _events(0.90, -0.5, 0.0) == ""
    assert _events(0.96, -0.5, 0.0) == "lock"


def test_a_wheel_in_the_air_or_unloaded_does_nothing():
    assert _events(1.0, -1.0, 0.0, touching=False) == ""
    assert _events(1.0, -1.0, 0.0, load=20.0) == ""
    assert _events(1.0, -1.0, 0.0, load=float("nan")) == ""


def test_low_speed_is_neither_a_lock_up_nor_a_slide():
    assert _events(1.0, -1.0, 0.0, speed=24 * KMH) == ""  # the last metre of a stop
    assert _events(1.0, -1.0, 0.0, speed=26 * KMH) == "lock"
    assert _events(1.0, 0.0, 0.8, speed=2.0) == ""  # full lock in the paddock
    assert _events(1.0, 0.0, 0.8, speed=4.0) == "slide"


def test_unknown_values_are_no_event():
    nan = float("nan")
    assert _events(nan, -1.0, 0.0) == ""
    assert _events(1.0, nan, nan) == ""
    assert _events(1.0, -1.0, 0.0, speed=nan) == ""


def test_a_lap_at_once_gives_what_each_sample_gives():
    rng = np.random.default_rng(7)
    n = 2_000
    fraction = rng.choice([0.2, 0.6, 0.9, 0.96, 1.0], n)
    ratio = rng.normal(0.0, 0.15, n)
    tan_slip = rng.normal(0.0, 0.2, n)
    load = rng.choice([10.0, 800.0, 4000.0], n)
    touching = rng.random(n) > 0.05
    speed = rng.uniform(0.0, 60.0, n)

    lock, spin, slide = classify(fraction, ratio, tan_slip, load, touching, speed)

    assert lock.dtype == spin.dtype == slide.dtype == bool
    assert lock.any() and spin.any() and slide.any()
    for i in range(n):
        one = classify(fraction[i], ratio[i], tan_slip[i], load[i], touching[i], speed[i])
        assert (bool(one[0]), bool(one[1]), bool(one[2])) == (lock[i], spin[i], slide[i])
    assert not (lock & spin).any(), "a wheel turns slower or faster than the road, not both"


def _row(**changes):
    row = {
        "corner": "FL",
        "temp_c": 40.0,
        "slip_frac": 0.2,
        "slip_ratio": 0.01,
        "load_n": 3000.0,
        "tan_slip": 0.01,
        "fx_n": 0.0,
        "fy_n": 500.0,
        "touching": True,
    }
    row.update(changes)
    return row


def test_state_of_a_snapshot_row():
    rolling = state_of(_row(), 30.0)
    assert rolling.on_ground and rolling.reserve == pytest.approx(0.8)
    assert not rolling.past_limit and not rolling.near_limit

    near = state_of(_row(slip_frac=0.75), 30.0)
    assert near.near_limit and not near.past_limit

    locked = state_of(_row(slip_frac=1.0, slip_ratio=-0.9), 30.0)
    assert locked.lock and locked.past_limit and locked.reserve == 0.0

    airborne = state_of(_row(touching=False, slip_frac=1.0, slip_ratio=-0.9), 30.0)
    assert airborne == tyre_state.TyreState(False, 1.0, False, False, False)


def test_a_row_reports_what_happened_since_the_snapshot_before():
    """The capture sees every sample; the snapshot shows one in ten."""
    row = _row(slip_frac=0.2, slip_frac_peak=1.0, spin=True)
    state = state_of(row, 30.0)
    assert state.spin and not state.lock and not state.slide
    assert state.reserve == 0.0, "the worst of the interval, not the instant of the snapshot"


def test_the_grip_that_is_shown_is_that_of_a_loaded_tyre_with_a_reading():
    assert grip_in_hand(_row()) == pytest.approx(0.8)
    assert grip_in_hand(_row(slip_frac_peak=0.9)) == pytest.approx(0.1)
    assert grip_in_hand(_row(slip_frac=1.0)) == 0.0
    for change in (
        {"touching": False},
        {"load_n": 0.0},
        {"slip_frac": None},
        {"slip_frac": True},
        {"slip_frac": "0.2"},
        {"slip_frac": math.nan},
        {"slip_frac": -0.1},
        {"slip_frac": 1.1},
    ):
        assert grip_in_hand(_row(**change)) is None, change
    # The nominal reserve of a wheel in the air is for the physics alone.
    assert state_of(_row(touching=False), 30.0).reserve == 1.0


def test_a_row_with_values_that_cannot_be_read_is_a_tyre_with_grip():
    state = state_of({"touching": True, "load_n": 3000.0, "slip_frac": None, "tan_slip": "x"}, 30.0)
    assert state.on_ground and state.reserve == 1.0 and not state.past_limit


@pytest.mark.parametrize(
    ("ratio", "tan_slip", "excess", "far"),
    [
        (-0.9637, 0.0253, 13.77, True),  # a locked wheel
        (0.25, 0.0, 3.57, True),  # 25 % of wheelspin
        (0.0, math.tan(math.radians(25)), 3.33, True),  # a slide at 25 degrees
        (0.0, math.tan(math.radians(15)), 1.91, False),  # a slide at 15: past, not far past
        (-0.15, 0.0, 2.14, False),
        (0.1125, 0.6384, 4.84, True),  # full throttle with the front washing out
    ],
)
def test_how_far_past_the_limit(ratio, tan_slip, excess, far):
    state = state_of(_row(slip_frac=1.0, slip_ratio=ratio, tan_slip=tan_slip), 30.0)
    assert state.past_limit
    assert state.excess == pytest.approx(excess, abs=0.01)
    assert state.far_past_limit is far


def test_no_excess_without_an_event():
    """A tyre at its peak has slip, about one peak of it, and no excess."""
    at_the_peak = state_of(_row(slip_frac=1.0, slip_ratio=0.07, tan_slip=0.0), 30.0)
    assert not at_the_peak.past_limit and at_the_peak.excess == 0.0
    assert not at_the_peak.far_past_limit
    assert state_of(_row(), 30.0).excess == 0.0


def test_the_excess_of_the_interval_counts_and_an_event_without_size_is_the_least():
    seen = state_of(_row(slip_frac=0.2, slip_frac_peak=1.0, lock=True, slip_excess=12.9), 30.0)
    assert seen.lock and seen.excess == pytest.approx(12.9) and seen.far_past_limit
    # A snapshot of a capture that does not report the size of its events.
    unsized = state_of(_row(slip_frac=0.2, slip_frac_peak=1.0, spin=True), 30.0)
    assert unsized.spin and unsized.excess == tyre_state.PAST_PEAK and not unsized.far_past_limit


def test_slip_in_peaks_of_a_lap_at_once():
    ratio = np.array([0.0, 0.07, -0.14, 0.0, np.nan])
    tan_slip = np.array([0.0, 0.0, 0.0, 0.28, 0.1])
    out = tyre_state.slip_in_peaks(ratio, tan_slip)
    assert out[:4] == pytest.approx([0.0, 1.0, 2.0, 2.0])
    assert np.isnan(out[4])
