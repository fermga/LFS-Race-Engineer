"""How much of a lap is driven on the theoretical line.

Pinned here:

* a car stays on the part of the line it was on, also where another one is closer;
* the share is of the metres driven with the line under a car of the usual width;
* a lap has a figure from its first hundred metres, and the last one only if it was seen;
* nothing is made up over a hole, in the pit lane or for another driver.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from lfs_telemetry.telemetry import line_share
from lfs_telemetry.telemetry.line_share import (
    FIRST_FIGURE_M,
    LOST_M,
    MAX_MOVE_M,
    UNDER_M,
    LineFollower,
    LineShare,
)
from lfs_telemetry.telemetry.track.loader import cached_theoretical_line

#: A round circuit of a kilometre, driven anticlockwise: its right is its outside.
LAP_M = 1000.0
RADIUS_M = LAP_M / (2.0 * math.pi)


def _place(along_m: float, right_m: float = 0.0) -> tuple[float, float]:
    angle, reach = along_m / RADIUS_M, RADIUS_M + right_m
    return reach * math.cos(angle), reach * math.sin(angle)


def _circle(points: int = 1000) -> np.ndarray:
    return np.array([_place(LAP_M * n / points) for n in range(points + 1)])


def _straights(*corners: tuple[float, float]) -> np.ndarray:
    """From corner to corner and back to the first one, with a point every ten metres."""
    points = []
    for start, end in zip(corners, (*corners[1:], corners[0]), strict=True):
        steps = math.ceil(math.dist(start, end) / 10.0)
        points.extend(np.linspace(start, end, steps, endpoint=False))
    return np.array([*points, corners[0]])


#: Exactly a kilometre.
SQUARE = _straights((0.0, 0.0), (0.0, 250.0), (250.0, 250.0), (250.0, 0.0))
#: Out and back along two straights 8 m apart, as in a narrow hairpin.
HAIRPIN = _straights((0.0, 0.0), (0.0, 400.0), (8.0, 400.0), (8.0, 0.0))


# ---------------------------------------------------------------------------
# The nearest point of the line
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("right_m", [-3.0, -0.5, 0.0, 0.5, 3.0])
@pytest.mark.parametrize("along_m", [0.5, 250.0, 999.5])
def test_the_offset_is_positive_with_the_car_to_the_right_of_the_line(along_m, right_m):
    line = LineFollower(_circle())
    spot = line.locate(*_place(along_m, right_m))
    assert line.length_m == pytest.approx(LAP_M, abs=0.01)
    assert spot.along_m == pytest.approx(along_m, abs=0.02)
    assert spot.offset_m == pytest.approx(right_m, abs=0.002)
    assert (spot.x, spot.y) == pytest.approx(_place(along_m), abs=0.02)


def test_a_car_stays_on_its_part_of_the_line_where_another_one_is_closer():
    line = LineFollower(HAIRPIN)
    line.locate(0.0, 200.0)
    # Wide to the right on the way out, and nearer to the way back.
    spot = line.locate(5.0, 212.0)
    assert (spot.along_m, spot.offset_m) == pytest.approx((212.0, 5.0))
    # The same place without a past is on the way back.
    line.forget()
    spot = line.locate(5.0, 212.0)
    assert (spot.along_m, spot.offset_m) == pytest.approx((400.0 + 8.0 + 188.0, 3.0))


def test_a_car_moved_somewhere_else_is_looked_for_on_the_whole_line():
    line = LineFollower(_circle())
    line.locate(*_place(100.0))
    # Off the road, but not so far that it is another place.
    assert line.locate(*_place(100.0, LOST_M - 1.0)).along_m == pytest.approx(100.0, abs=0.02)
    assert line.locate(*_place(600.0)).along_m == pytest.approx(600.0, abs=0.02)


def test_a_repeated_point_of_the_line_changes_nothing():
    twice, once = (
        LineFollower(points).locate(*_place(333.0, 1.0))
        for points in (np.repeat(_circle(200), 2, axis=0), _circle(200))
    )
    assert twice == pytest.approx(once)


@pytest.mark.parametrize(
    ("along_m", "back_m", "ahead_m"),
    [(505.0, 30.0, 170.0), (10.0, 32.0, 170.0), (990.0, 30.0, 172.0), (0.0, 0.0, 0.0)],
)
def test_a_stretch_covers_what_is_asked_in_driving_order(along_m, back_m, ahead_m):
    stretch = LineFollower(SQUARE).stretch(along_m, back_m, ahead_m)
    # One point after another, also over the finish line, and no more than needed.
    assert np.all(np.diff(stretch) % 100 == 1)
    before = (along_m - back_m - stretch[0] * 10.0) % LAP_M
    after = (stretch[-1] * 10.0 - along_m - ahead_m) % LAP_M
    assert 0.0 <= before < 10.0 and 0.0 < after <= 10.0


def test_a_stretch_is_never_longer_than_the_lap():
    stretch = LineFollower(SQUARE).stretch(300.0, 5000.0, 5000.0)
    assert stretch.size == 101  # all of it, and it closes
    assert stretch[0] == stretch[-1] and set(stretch.tolist()) == set(range(100))


# ---------------------------------------------------------------------------
# The share of a lap
# ---------------------------------------------------------------------------


@pytest.fixture()
def share(monkeypatch) -> LineShare:
    lines = {"BL1": _circle(), "SO1": _circle()}
    monkeypatch.setattr(line_share, "cached_theoretical_line", lines.get)
    return LineShare()


def _snap(lap, along_m: float, right_m: float = 0.0, *, own=None, **more) -> dict:
    x, y = _place(along_m, right_m)
    row = {"view": True, "plid": 1, "name": "A", "lap": lap, "in_pit": False} | (own or {})
    other = {"view": False, "plid": 2, "name": "B", "lap": 1, "x": 0.0, "y": 0.0}
    snap = {"track": "BL1", "session_generation": 1, "insim_connected": True}
    pose = {"x": x, "y": y, "heading_rad": 0.0, "vx_ms": 0.0, "vy_ms": 0.0, "yaw_rate": 0.0}
    return snap | {"standings": [other, row], "view_pose": pose} | more


def _drive(share, lap, start_m, end_m, right_m=0.0, *, step_m=4.0, **more) -> None:
    for along_m in np.arange(start_m, end_m + 0.001, step_m):
        share.update(_snap(lap, float(along_m), right_m, **more))


def test_the_share_is_the_part_of_the_lap_with_the_line_under_the_car(share):
    _drive(share, 1, 0.0, 600.0, UNDER_M - 0.1)
    _drive(share, 1, 604.0, 996.0, -UNDER_M - 0.1)
    assert share.shares() == (pytest.approx(60, abs=1), None)
    _drive(share, 2, 0.0, 800.0)
    assert share.shares() == (100, pytest.approx(60, abs=1))


def test_a_hundred_is_a_lap_that_never_left_the_line(share):
    _drive(share, 1, 0.0, 996.0)
    assert share.shares()[0] == 100
    other = LineShare()
    _drive(other, 1, 0.0, 700.0)
    _drive(other, 1, 704.0, 708.0, 1.5)
    _drive(other, 1, 712.0, 996.0)
    assert other.shares()[0] == 99  # rounded down


def test_a_lap_has_a_figure_from_its_first_hundred_metres(share):
    _drive(share, 1, 0.0, FIRST_FIGURE_M - 4.0)
    assert share.shares() == (None, None)
    _drive(share, 1, FIRST_FIGURE_M, FIRST_FIGURE_M + 4.0)
    assert share.shares() == (100, None)


@pytest.mark.parametrize(("start_m", "figure"), [(80.0, 100), (120.0, None)])
def test_the_last_lap_has_a_figure_only_if_nearly_all_of_it_was_seen(share, start_m, figure):
    _drive(share, 1, start_m, 996.0)
    share.update(_snap(2, 0.0))
    assert share.shares()[1] == figure


@pytest.mark.parametrize("following", [2, 4, 0, 1])
def test_only_the_next_lap_is_the_end_of_this_one(share, following):
    _drive(share, 1, 0.0, 996.0)
    share.update(_snap(following, 0.0))
    now, last = share.shares()
    assert last == (100 if following == 2 else None)
    assert now == (100 if following == 1 else None)


@pytest.mark.parametrize(
    "change",
    [
        {"own": {"plid": 9}},
        {"own": {"name": "C"}},
        {"session_generation": 2},
        {"track": "SO1"},
    ],
)
def test_another_driver_session_or_circuit_starts_again(share, change):
    _drive(share, 1, 0.0, 996.0)
    share.update(_snap(2, 0.0, **change))
    assert share.shares() == (None, None)
    _drive(share, 2, 4.0, 200.0, 3.0, **change)
    assert share.shares() == (0, None)


def test_nothing_is_counted_over_a_hole_or_going_backwards(share):
    _drive(share, 1, 0.0, 200.0)
    # Moved on: what is between is not known.
    _drive(share, 1, 200.0 + MAX_MOVE_M + 5.0, 400.0, 3.0)
    now = share.shares()[0]
    assert now == pytest.approx(100.0 * 200.0 / 332.0, abs=1.5)
    # Back along the road after a spin, on the line.
    _drive(share, 1, 400.0, 300.0, step_m=-4.0)
    assert share.shares()[0] == now


def test_the_pit_lane_does_not_count_and_the_figure_waits(share):
    _drive(share, 1, 0.0, 300.0)
    _drive(share, 1, 304.0, 500.0, 12.0, own={"in_pit": True})
    assert share.shares()[0] == 100
    # The first reading back on the road begins a stretch of its own.
    share.update(_snap(1, 504.0, 12.0))
    assert share.shares()[0] == 100
    _drive(share, 1, 508.0, 804.0, 12.0)
    assert share.shares()[0] == pytest.approx(50, abs=1)


@pytest.mark.parametrize("gone", [{"insim_connected": False}, {"capture_ended": True}])
def test_nothing_is_counted_without_a_signal(share, gone):
    _drive(share, 1, 0.0, 300.0)
    _drive(share, 1, 304.0, 340.0, 3.0, **gone)
    _drive(share, 1, 344.0, 348.0)
    assert share.shares()[0] == 100


def test_a_car_that_stands_adds_nothing_and_one_that_crawls_is_followed(share):
    _drive(share, 1, 0.0, 200.0)
    for _ in range(50):
        share.update(_snap(1, 200.0, 3.0))
    assert share.shares()[0] == 100
    # Centimetre by centimetre it still gets somewhere.
    _drive(share, 1, 200.0, 220.0, 3.0, step_m=0.05)
    assert share.shares()[0] == pytest.approx(100.0 * 200.0 / 220.0, abs=1.5)


def test_every_view_brings_the_snapshot_and_it_counts_once(share):
    snaps = [_snap(1, along_m, 0.0 if along_m < 150 else 3.0) for along_m in range(0, 301, 4)]
    for snap in snaps:
        for _view in range(3):
            share.update(snap)
    alone = LineShare()
    for snap in snaps:
        alone.update(snap)
    assert share.shares() == alone.shares() == (pytest.approx(50, abs=1), None)


def test_the_place_from_outsim_is_better_than_the_one_of_the_table(share):
    aside = dict(zip("xy", _place(0.0), strict=True))  # the row says it never moves
    _drive(share, 1, 0.0, 200.0, own=aside)
    assert share.shares()[0] == 100
    # Without OutSim the table has it, to the decimetre.
    table = LineShare()
    for along_m in range(0, 201, 4):
        x, y = (round(value, 1) for value in _place(along_m, 0.5 if along_m < 100 else 1.2))
        table.update(_snap(1, along_m, own={"x": x, "y": y}, view_pose=None))
    assert table.shares()[0] == pytest.approx(50, abs=1)


@pytest.mark.parametrize(
    "broken",
    [
        {"standings": None},
        {"standings": []},
        {"track": None},
        {"track": "AU1"},  # an open area has no line
        {"own": {"lap": None}},
        {"view_pose": {"x": None, "y": 3.0}},
        {"view_pose": {"x": math.nan, "y": 3.0}},
    ],
)
def test_what_cannot_be_read_has_no_figure(share, broken):
    for along_m in range(0, 400, 4):
        share.update(_snap(1, along_m, **broken) if "own" in broken else _snap(1, along_m) | broken)
    assert share.shares() == (None, None)


def test_the_line_of_a_real_circuit_driven_to_the_centimetre_is_a_hundred(monkeypatch):
    monkeypatch.setattr(line_share, "UNDER_M", 0.05)  # never even that far from it
    line, share = cached_theoretical_line("BL1"), LineShare()
    for x, y in line.round(2).tolist():
        share.update(_snap(1, 0.0, view_pose={"x": x, "y": y}))
    assert share.shares()[0] == 100
