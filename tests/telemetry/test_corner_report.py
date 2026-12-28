"""What a lap did in each corner (``telemetry.corner_report``)."""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import LapTelemetry
from lfs_telemetry.telemetry.corner_report import (
    APPROACH_M,
    HOLDS_KMH,
    SLOWS_KMH,
    corner_figures,
    corner_table,
    slowing_points,
    zone_times,
    zones,
)
from lfs_telemetry.telemetry.observables import CarSpec

G = 9.80665
N = 3001  # one sample per metre of a 3000 m lap


@dataclass(frozen=True)
class Corner:
    number: int
    start_m: float
    apex_m: float
    end_m: float
    kind: str = "right"


FIRST = Corner(1, 400.0, 450.0, 500.0)
SECOND = Corner(2, 600.0, 650.0, 700.0)


def _lap(name: str = "a.csv", *, slow: float = 20.0, **channels) -> LapTelemetry:
    """3000 m at 50 m/s, slowing to ``slow`` m/s around 450 m (a V from 350 to 550 m)."""
    position = np.linspace(0.0, 3000.0, N)
    speed = np.full(N, 50.0)
    dip = np.abs(position - 450.0) < 100.0
    speed[dip] = slow + (50.0 - slow) * np.abs(position[dip] - 450.0) / 100.0
    step = np.diff(position) / ((speed[1:] + speed[:-1]) / 2.0)
    clock = np.concatenate(([0.0], np.cumsum(step)))
    raw = pd.DataFrame(
        {"time_ms": clock * 1000.0, "current_lap_dist_m": position, "speed_ms": speed}
    )
    lap = LapTelemetry(raw=raw, car=CarSpec(), source_path=Path(name))
    lap._enriched_cache = raw.assign(**channels)
    return lap


def _between(low: float, high: float) -> np.ndarray:
    position = np.linspace(0.0, 3000.0, N)
    return ((position >= low) & (position < high)).astype(float)


def test_the_speeds_and_the_time_of_a_lap_through_a_corner():
    lap = _lap()

    figures = corner_figures(lap, FIRST)

    assert figures is not None
    assert figures.entry_kmh == pytest.approx(35.0 * 3.6, abs=0.5)  # half way down the V
    assert figures.min_kmh == pytest.approx(20.0 * 3.6, abs=0.5)
    assert figures.exit_kmh == pytest.approx(35.0 * 3.6, abs=0.5)
    assert figures.min_speed_at_m == pytest.approx(450.0, abs=1.0)
    # 50 m from 35 to 20 m/s and 50 m back: 2 x 50 x ln(35/20) / 15 seconds.
    assert figures.time_s == pytest.approx(2 * 50.0 * np.log(35.0 / 20.0) / 15.0, rel=0.01)
    # Without the channels for them, the rest is empty, not invented.
    assert figures.brake_from_m is None and figures.full_throttle_from_m is None
    assert figures.balance_deg is None
    assert (figures.locked_s, figures.spinning_s) == (0.0, 0.0)


def test_where_the_brake_goes_on_and_the_throttle_is_floored_again():
    brake = _between(340.0, 380.0) + _between(400.0, 440.0)  # released and pressed again
    throttle = 1.0 - _between(330.0, 480.0)
    lap = _lap(brake=brake, throttle=throttle)

    figures = corner_figures(lap, FIRST)

    assert figures.brake_from_m == pytest.approx(340.0, abs=1.0), "the first press, on the way in"
    assert figures.full_throttle_from_m == pytest.approx(480.0, abs=1.0)


def test_the_braking_for_the_corner_before_is_not_this_ones():
    lap = _lap(brake=_between(340.0, 440.0))

    alone = corner_figures(lap, SECOND)
    in_order = corner_table([lap], [FIRST, SECOND])

    # Looked at on its own, the second corner finds the braking for the first one...
    assert alone.brake_from_m == pytest.approx(350.0, abs=1.0)
    # ...the table knows where the first corner ends.
    assert in_order[0][0].brake_from_m == pytest.approx(340.0, abs=1.0)
    assert in_order[1][0].brake_from_m is None, "the second corner was not braked for"


def test_seconds_past_the_limit_and_the_balance_inside_the_corner_only():
    balance = np.where(_between(400.0, 500.0) > 0, np.radians(3.0), np.radians(-20.0))
    lap = _lap(
        wheel_FL_lockup=_between(380.0, 420.0),  # half of it before the corner
        wheel_RL_wheelspin=_between(460.0, 480.0),
        wheel_FR_sliding=_between(440.0, 460.0),
        wheel_RR_sliding=_between(900.0, 950.0),  # on the straight
        slip_angle_balance_rad=balance,
        accel_lat_mps2=_between(400.0, 500.0) * 1.1 * G,
    )

    figures = corner_figures(lap, FIRST)

    seconds_per_metre_at_20 = 1.0 / 20.0
    assert 0.0 < figures.locked_s < 40.0 * seconds_per_metre_at_20
    assert figures.spinning_s > 0.0 and figures.sliding_front_s > 0.0
    assert figures.sliding_rear_s == 0.0
    assert figures.balance_deg == pytest.approx(3.0)
    assert figures.peak_lateral_g == pytest.approx(1.1)


def test_a_lap_that_does_not_reach_the_corner_has_no_figures():
    far = Corner(9, 5000.0, 5050.0, 5100.0)
    assert corner_figures(_lap(), far) is None
    assert corner_table([_lap()], [far]) == [[None]]


def test_the_zones_cover_the_lap_and_their_times_add_up_to_it():
    lap = _lap()
    cut = zones([SECOND, FIRST], 3000.0)  # given out of order

    assert [(zone.start_m, zone.end_m, zone.corner) for zone in cut] == [
        (0.0, 400.0, None),
        (400.0, 500.0, 1),
        (500.0, 600.0, None),
        (600.0, 700.0, 2),
        (700.0, 3000.0, None),
    ]
    assert [(zone.after, zone.before) for zone in cut if zone.corner is None] == [
        (0, 1),
        (1, 2),
        (2, 0),
    ]
    times = zone_times(lap, cut)
    assert times.sum() == pytest.approx(lap.time_s[-1] - lap.time_s[0], abs=1e-6)
    assert times[3] == pytest.approx(100.0 / 50.0, abs=0.01), "a corner taken flat"


def test_a_slower_lap_shows_where_it_lost_the_time():
    reference, slower = _lap("ref.csv", slow=20.0), _lap("slow.csv", slow=10.0)
    cut = zones([FIRST, SECOND], 3000.0)

    lost = zone_times(slower, cut) - zone_times(reference, cut)

    assert lost[1] > 0.5, "in the first corner"
    assert lost[3] == pytest.approx(0.0, abs=1e-6), "not in the second"
    assert lost[4] == pytest.approx(0.0, abs=1e-6), "nor on the straight"
    total = (slower.time_s[-1] - slower.time_s[0]) - (reference.time_s[-1] - reference.time_s[0])
    assert lost.sum() == pytest.approx(total, abs=1e-6)


def test_corners_that_overlap_or_cross_the_line_do_not_break_the_cut():
    late = Corner(3, 2950.0, 2990.0, 3100.0)  # reaches past the finish line
    overlapping = Corner(2, 480.0, 520.0, 560.0)  # starts inside the first corner
    cut = zones([FIRST, overlapping, late], 3000.0)

    assert cut[0].start_m == 0.0 and cut[-1].end_m == 3000.0
    for before, after in itertools.pairwise(cut):
        assert before.end_m == after.start_m, "no gap and no overlap"
    assert [zone.corner for zone in cut] == [None, 1, 2, None, 3]
    assert zones([], 3000.0) == zones([], 3000.0) and len(zones([], 3000.0)) == 1


# ---------------------------------------------------------------------------
# Where a lap began to slow down, read off its speed alone
# ---------------------------------------------------------------------------


def _speed_kmh(
    *dips: tuple[float, float, float], top: float = 180.0
) -> tuple[np.ndarray, np.ndarray]:
    """A speed every 2 m of 1500 m: ``top``, down to a floor round each ``(middle, floor, reach)``."""
    position = np.arange(0.0, 1500.1, 2.0)
    kmh = np.full(position.size, top)
    for middle, floor, reach in dips:
        near = np.abs(position - middle) < reach
        kmh[near] = np.minimum(
            kmh[near], floor + (top - floor) * np.abs(position[near] - middle) / reach
        )
    return position, kmh


def test_a_lap_slows_down_from_the_last_place_where_it_went_as_fast_as_on_the_way_in():
    position, kmh = _speed_kmh((450.0, 80.0, 100.0))
    # Flat out to 350 m and down to 80 km/h at the apex.
    assert slowing_points(position, kmh, [FIRST]) == [350.0]
    # A car that still gains speed on the way in slows down from where it is quickest.
    rising = kmh + np.where(position < 350.0, (position - 350.0) * 0.02, 0.0)
    assert slowing_points(position, rising, [FIRST]) == [350.0]
    # One that loses half a km/h or less is still as fast: the wind, a bump, a rounding.
    wavering = kmh.copy()
    wavering[(position >= 300.0) & (position <= 350.0)] -= HOLDS_KMH
    assert slowing_points(position, wavering, [FIRST]) == [350.0]
    wavering[(position >= 300.0) & (position <= 350.0)] -= 0.2
    assert slowing_points(position, wavering, [FIRST]) == [298.0]


def test_a_corner_that_costs_little_speed_is_not_slowed_down_for():
    position, _ = _speed_kmh()
    for lost, slows in ((SLOWS_KMH + 0.6, True), (SLOWS_KMH - 0.5, False), (0.0, False)):
        _, kmh = _speed_kmh((450.0, 180.0 - lost, 100.0))
        assert (slowing_points(position, kmh, [FIRST]) != [None]) is slows, lost
    # What counts is what it lost from the last place where it was as fast: exactly that
    # much is enough, and a hundredth less is not.
    stepped = np.where(position <= 350.0, 180.0, 180.0 - SLOWS_KMH)
    assert slowing_points(position, stepped, [FIRST]) == [350.0]
    assert slowing_points(
        position, np.where(position <= 350.0, 180.0, stepped + 0.01), [FIRST]
    ) == [None]


def test_what_a_lap_slowed_down_for_the_corner_before_is_not_for_this_one():
    # Down to 80 for the first corner, back up to 163 and down to 100 for the second.
    position, kmh = _speed_kmh((450.0, 80.0, 100.0), (650.0, 100.0, 150.0))
    first, second = slowing_points(position, kmh, [FIRST, SECOND])
    assert first == 350.0
    # Where it was quickest between the two corners, not on the straight before the first.
    assert second == pytest.approx(532.0, abs=2.0) and second >= FIRST.end_m
    # Looked at on its own, the second corner would be given the straight before the first.
    assert slowing_points(position, kmh, [SECOND]) == [350.0]
    # A car that is still slowing down when the first corner ends: what it did inside
    # that corner is not for the second one either.
    _, kmh = _speed_kmh((450.0, 80.0, 100.0), (650.0, 40.0, 300.0))
    assert kmh[position == FIRST.start_m][0] > kmh[position == FIRST.end_m][0] == 110.0
    assert slowing_points(position, kmh, [FIRST, SECOND])[1] == FIRST.end_m
    # A corner further on than the approach is long is looked at from the approach only.
    far = Corner(3, 1300.0, 1350.0, 1400.0)
    _, kmh = _speed_kmh((450.0, 80.0, 100.0), (1350.0, 100.0, 100.0))
    kmh[position < 400.0] += 20.0  # quicker still long before it
    assert slowing_points(position, kmh, [far]) == [1250.0]
    assert 1300.0 - APPROACH_M < 1250.0


def test_a_car_that_leaves_a_corner_faster_than_it_came_slowed_down_on_the_way_in():
    position, _ = _speed_kmh()
    # 120 km/h up to 420 m, down to 80 at the apex and out of the corner at 150.
    kmh = np.interp(
        position, [0.0, 420.0, 450.0, 500.0, 1500.0], [120.0, 120.0, 80.0, 150.0, 150.0]
    )
    assert slowing_points(position, kmh, [FIRST]) == [420.0]


def test_a_corner_without_speed_has_no_place_and_gaps_are_passed_over():
    position, kmh = _speed_kmh((450.0, 80.0, 100.0), (650.0, 100.0, 100.0))
    holed = kmh.copy()
    holed[(position >= SECOND.start_m) & (position <= SECOND.end_m)] = np.nan
    assert slowing_points(position, holed, [FIRST, SECOND]) == [350.0, None]
    # A hole on the way in is not a place where the car went fast.
    holed = kmh.copy()
    holed[(position > 340.0) & (position < 360.0)] = np.nan
    assert slowing_points(position, holed, [FIRST]) == [340.0]
    assert slowing_points(position, kmh, []) == []
    assert slowing_points(np.array([]), np.array([]), [FIRST]) == [None]
