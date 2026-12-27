"""The pictures of how the tyres go: the grip in hand lap by lap, and the air by sector."""

from __future__ import annotations

import math
from typing import Any

import pytest

from lfs_telemetry.telemetry.lap_pace import PIT_MARK
from lfs_telemetry.telemetry.tyre_laps import TREND_LAPS
from lfs_telemetry.telemetry.tyre_trend import (
    LEAST_C,
    LEAST_PCT,
    MEAN,
    Mark,
    TrendView,
    air_trend,
    grip_trend,
)

_CORNERS = ("FL", "FR", "RL", "RR")


def _four(values) -> dict[str, float]:
    return dict(zip(_CORNERS, values, strict=True))


def _lap(number: int, grip=(60, 60, 60, 60), *sectors) -> dict[str, Any]:
    air = sectors or ((40, 40, 40, 40),)
    return {"lap": number, "grip_pct": _four(grip), "sectors_c": [_four(s) for s in air]}


def _snap(*laps: dict[str, Any]) -> dict[str, Any]:
    return {"tyre_trend": {"laps": list(laps)}}


def test_a_lap_is_higher_the_more_grip_was_left_and_the_mean_of_the_four_comes_first():
    view = grip_trend(_snap(*(_lap(n, (60 - (n - 3), 62 - (n - 3), 70, 68)) for n in range(3, 8))))
    assert [tyre.wheel for tyre in view.tyres] == [MEAN, *_CORNERS]
    assert [tyre.last for tyre in view.tyres] == [63.0, 56.0, 58.0, 70.0, 68.0]
    mean, front_left, _front_right, rear_left, _rear_right = (tyre.lines for tyre in view.tyres)
    # Five laps from one side to the other, each at its own number.
    assert [across for across, _down in mean[0]] == [0.0, 0.25, 0.5, 0.75, 1.0]
    # From 70 at the top to 56 at the foot, with some room over and under them.
    assert {down for _across, down in rear_left[0]} == {0.054}
    assert [down for _across, down in mean[0]] == [0.372, 0.404, 0.436, 0.468, 0.5]
    assert front_left[0][-1] == (1.0, 0.946)
    # A round figure or two across, where a lap of that grip would be.
    assert [(mark.value, mark.down) for mark in view.marks] == [(60, 0.691), (70, 0.054)]
    assert view.laps == ((0.0, "3"), (1.0, "7"))
    # The mean of the four loses half a point a lap.
    assert view.trend == -0.5 and view.known == 5


def test_laps_that_are_as_good_as_equal_do_not_look_like_mountains():
    view = grip_trend(_snap(*(_lap(n) for n in range(1, 4))))
    assert {down for tyre in view.tyres for line in tyre.lines for _across, down in line} == {0.5}
    assert [(mark.value, mark.down) for mark in view.marks] == [(55, 1.0), (60, 0.5), (65, 0.0)]
    assert view.marks[-1].value - view.marks[0].value == LEAST_PCT
    # Few laps do not stretch from side to side, and say nothing of a trend yet.
    assert [across for across, _down in view.tyres[0].lines[0]] == [0.0, 0.25, 0.5]
    assert view.trend is None and view.known == 3


def test_a_lap_through_the_pits_is_missing_and_the_lines_begin_again_after_it():
    view = grip_trend(_snap(_lap(3), _lap(4), _lap(6), _lap(7)))
    for tyre in view.tyres:
        assert [[across for across, _down in line] for line in tyre.lines] == [
            [0.0, 0.25],
            [0.75, 1.0],
        ]
    assert view.laps == ((0.0, "3"), (1.0, "7"), (0.5, PIT_MARK))
    # Two laps since the stop are no trend.
    assert view.trend is None and view.known == 4


def test_the_trend_is_that_of_the_last_laps_of_the_run_and_zero_has_no_sign():
    steady = grip_trend(_snap(*(_lap(n) for n in range(1, 9))))
    assert steady.trend == 0.0 and math.copysign(1.0, steady.trend) == 1.0
    # Eight laps: the first three fell fast, the last five rise slowly.
    grips = [80, 70, 60, 60, 60.2, 60.4, 60.6, 60.8]
    rising = grip_trend(_snap(*(_lap(n, (g, g, g, g)) for n, g in enumerate(grips, 1))))
    assert rising.trend == 0.2


def test_the_picture_holds_the_laps_of_the_pace_and_a_count_that_goes_back_starts_again():
    many = grip_trend(_snap(*(_lap(n) for n in range(1, TREND_LAPS + 4))))
    assert many.known == TREND_LAPS
    assert many.laps == ((0.0, "4"), (1.0, str(TREND_LAPS + 3)))
    again = grip_trend(_snap(_lap(8), _lap(9), _lap(1), _lap(2)))
    assert again.laps == ((0.0, "1"), (0.25, "2")) and again.known == 2


@pytest.mark.parametrize(
    "snap",
    [
        {},
        {"tyre_trend": None},
        {"tyre_trend": {"laps": None}},
        {"tyre_trend": {"laps": ["lap", 7]}},
        _snap({"lap": 0, "grip_pct": _four((1, 2, 3, 4)), "sectors_c": [_four((1, 2, 3, 4))]}),
        _snap({"lap": True, "grip_pct": _four((1, 2, 3, 4)), "sectors_c": [_four((1, 2, 3, 4))]}),
        _snap(
            {"lap": 3, "grip_pct": {"FL": 1, "FR": 2, "RL": 3}, "sectors_c": [_four((1, 2, 3, 4))]}
        ),
        _snap(
            {"lap": 3, "grip_pct": _four((1, 2, math.nan, 4)), "sectors_c": [_four((1, 2, 3, 4))]}
        ),
        _snap({"lap": 3, "grip_pct": _four((1, 2, True, 4)), "sectors_c": [_four((1, 2, 3, 4))]}),
        _snap({"lap": 3, "grip_pct": _four((1, 2, 3, 4)), "sectors_c": []}),
        _snap({"lap": 3, "grip_pct": _four((1, 2, 3, 4)), "sectors_c": [None]}),
        _snap({"lap": 3, "grip_pct": _four((1, 2, 3, 4))}),
    ],
)
def test_without_a_whole_lap_that_can_be_read_there_is_no_picture(snap):
    assert grip_trend(snap) == TrendView()
    assert air_trend(snap) == TrendView()


def test_the_air_of_each_tyre_is_drawn_where_each_sector_ends():
    cool = (40, 40, 40)
    view = air_trend(
        _snap(
            _lap(5, (60,) * 4, (50, *cool), (52, *cool), (54, *cool)),
            _lap(6, (60,) * 4, (56, *cool), (58, *cool), (60, *cool)),
        )
    )
    # Each tyre by itself: there is no mean of temperatures to look at.
    assert [tyre.wheel for tyre in view.tyres] == list(_CORNERS)
    front_left = view.tyres[0]
    assert front_left.last == 60.0
    (line,) = front_left.lines
    # The picture begins where the first sector ends; a lap ends at its number.
    assert [across for across, _down in line] == [0.0, 0.083, 0.167, 0.25, 0.333, 0.417]
    assert line[0][1] == 0.5 and line[-1][1] == 0.054
    assert {down for tyre in view.tyres[1:] for _across, down in tyre.lines[0]} == {0.946}
    assert view.marks == (
        Mark(0.946, 40, False, False),
        Mark(0.5, 50, True, False),
        Mark(0.054, 60, False, True),
    )
    assert view.laps == ((0.167, "5"), (0.417, "6"))
    assert view.trend is None and view.known == 2


def test_the_air_keeps_at_least_some_degrees_from_top_to_foot_and_breaks_at_a_stop():
    view = air_trend(
        _snap(_lap(2, (60,) * 4, (41,) * 4, (42,) * 4), _lap(4, (60,) * 4, (43,) * 4, (42,) * 4))
    )
    # Two degrees between the coolest and the warmest: five of them are half the picture.
    assert [(mark.value, mark.down) for mark in view.marks] == [(40, 0.7), (45, 0.2)]
    assert (view.marks[0].down - view.marks[1].down) * LEAST_C == pytest.approx(5.0)
    for tyre in view.tyres:
        assert [len(line) for line in tyre.lines] == [2, 2]
    assert view.laps[-1][1] == PIT_MARK


def test_a_lap_timed_in_another_number_of_sectors_is_left_out_of_the_air():
    snap = _snap(
        _lap(3, (60,) * 4, (41,) * 4, (42,) * 4),
        _lap(4, (60,) * 4, (43,) * 4, (44,) * 4, (45,) * 4),
        _lap(5, (60,) * 4, (46,) * 4, (47,) * 4, (48,) * 4),
    )
    view = air_trend(snap)
    assert view.known == 2 and [text for _across, text in view.laps] == ["4", "5"]
    # Its grip is as good as that of any other lap.
    assert grip_trend(snap).known == 3
