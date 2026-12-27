"""The picture of the pace that the overlay and the engineer's page draw."""

from __future__ import annotations

from typing import Any

import pytest

from lfs_telemetry.telemetry.lap_averages import PACE_LAPS
from lfs_telemetry.telemetry.lap_pace import PIT_MARK, PaceView, lap_pace


def _row(place: int, first: int, *seconds: float | None, view: bool = False) -> dict[str, Any]:
    """A car whose laps begin with the number *first*. ``None``: it went through the pits."""
    laps = [[n, round(1000 * s)] for n, s in enumerate(seconds, first) if s is not None]
    return {"pos": place, "plid": 10 + place, "view": view, "recent_laps": laps}


def test_a_lap_is_higher_the_faster_and_farther_to_the_right_the_later_it_was():
    rows = [
        _row(1, 4, *[59.5] * 10),
        _row(2, 3, *[60.0] * 9, 60.5, view=True),
        _row(3, 3, *[60.9] * 10),
        _row(4, 3, *[58.0] * 10),
    ]
    view = lap_pace(rows, "race")
    # The car ahead is on its next lap: the picture ends there and holds ten.
    assert view.laps == ((0.0, "4"), (1.0, "13"))
    # In the order in which the lines end, each car in its place.
    assert [(car.row, car.place, car.own, car.last_ms) for car in view.cars] == [
        (0, 1, False, 59_500),
        (1, 2, True, 60_500),
        (2, 3, False, 60_900),
    ]
    ahead, own, behind = (car.lines[0] for car in view.cars)
    assert ahead == tuple((round(n / 9, 3), 0.054) for n in range(10))
    assert own == (*((round(n / 9, 3), 0.372) for n in range(8)), (0.889, 0.691))
    assert {down for _across, down in behind} == {0.946}
    assert view.best == (0.0, 0.372)
    # The line of the whole second is where a lap of that time would be.
    assert [(line.down, line.seconds) for line in view.seconds] == [(0.372, 60)]
    assert view.trend_s == 0.1 and view.known == 10


def test_a_car_that_is_laps_ahead_is_compared_by_the_same_laps():
    """The ones it has done since are not laps the observed car knows anything about."""
    rows = [_row(1, 8, *(57 + n / 10 for n in range(10))), _row(2, 3, *[60.0] * 10, view=True)]
    leader, own = lap_pace(rows, "race").cars
    assert [round(4 + 9 * across) for across, _down in leader.lines[0]] == [8, 9, 10, 11, 12, 13]
    assert leader.last_ms == 57_500 and own.last_ms == 60_000


@pytest.mark.parametrize("mode", ["practice", "qualifying", None])
def test_only_a_race_has_cars_to_compare_with(mode):
    rows = [_row(1, 1, 60, 60), _row(2, 1, 61, 61, view=True), _row(3, 1, 62, 62)]
    view = lap_pace(rows, mode)
    assert [(car.row, car.place) for car in view.cars] == [(1, None)]


def test_a_car_is_compared_only_from_the_place_next_to_it():
    """Until its position is known a car can be in any row."""
    rows = [_row(1, 1, 60, 60), _row(3, 1, 61, 61, view=True), _row(0, 1, 62, 62)]
    assert [car.row for car in lap_pace(rows, "race").cars] == [1]


def test_laps_as_good_as_equal_do_not_look_like_mountains():
    view = lap_pace([_row(1, 1, 60.00, 60.05, 60.02, 60.04, view=True)], "practice")
    assert [down for _across, down in view.cars[0].lines[0]] == [0.475, 0.525, 0.495, 0.515]


def test_a_spoilt_lap_stays_at_the_foot_and_the_others_keep_their_height():
    clean = [60.0, 60.4, 60.8, 61.2, 60.0]
    calm = lap_pace([_row(1, 1, *clean, view=True)], "practice").cars[0].lines[0]
    spoilt = lap_pace([_row(1, 1, *clean, 75.0, view=True)], "practice").cars[0].lines[0]
    assert [down for _across, down in spoilt[:5]] == [down for _across, down in calm]
    assert spoilt[5] == (1.0, 1.0)


def test_a_stop_breaks_the_line_and_is_marked_between_the_laps():
    view = lap_pace([_row(1, 1, 60, 60, 61, None, None, 60, 59, view=True)], "practice")
    assert [len(line) for line in view.cars[0].lines] == [3, 2]
    assert view.laps == ((0.0, "1"), (1.0, "7"), (0.583, PIT_MARK))
    # Two laps are not a trend, however many there were before the stop.
    assert view.trend_s is None and view.known == 5


def test_the_first_laps_do_not_fill_the_width():
    one = lap_pace([_row(1, 2, 60, view=True)], "practice")
    assert one.cars[0].lines == (((0.0, 0.5),),) and one.laps == ((0.0, "2"),)
    three = lap_pace([_row(1, 2, 60, 60, 60, view=True)], "practice")
    assert [across for across, _down in three.cars[0].lines[0]] == [0.0, 0.25, 0.5]
    assert three.laps == ((0.0, "2"), (0.5, "4"))


def test_without_a_whole_lap_of_the_observed_car_its_rivals_are_still_seen():
    rows = [_row(1, 1, 60, 60, 60), _row(2, 1, view=True)]
    view = lap_pace(rows, "race")
    assert [car.own for car in view.cars] == [False]
    assert view.best is None and view.known == 0


@pytest.mark.parametrize(
    "rows",
    [
        [],
        [_row(1, 1, 60, 60)],  # nobody is observed
        [_row(1, 1, view=True)],
        [{"pos": 1, "view": True}],
        [{"pos": 1, "view": True, "recent_laps": "60"}],
        [{"pos": 1, "view": True, "recent_laps": [None, 60, [1], [0, 60_000], [2, True], [3, 0]]}],
    ],
)
def test_there_is_no_picture_without_a_lap_to_show(rows):
    assert lap_pace(rows, "race") == PaceView()


@pytest.mark.parametrize(
    ("times", "down", "far", "under"),
    [
        ((60.2, 60.2, 60.9, 60.9, 60.9), 0.95, False, False),
        # A line runs through its place at the left, over the line of the second.
        ((60.9, 60.9, 60.2, 60.2, 60.2), 0.95, True, False),
        # It does at both ends: where it always is.
        ((60.9, 60.9, 60.2, 60.2, 60.9), 0.95, False, False),
        # There is no room over the line of the second.
        ((59.95, 59.95, 60.5, 60.9, 60.9), 0.1, False, True),
    ],
)
def test_the_figure_of_a_second_goes_where_no_line_runs_through_it(times, down, far, under):
    view = lap_pace([_row(1, 1, *times, view=True)], "practice")
    line = view.seconds[-1 if down > 0.5 else 0]
    assert (line.down, line.far, line.under) == (pytest.approx(down, abs=0.01), far, under)


@pytest.mark.parametrize(
    ("best", "seconds"),
    [
        (60.0, [60, 61]),
        (120.1, [120, 122]),  # over 3 % of a longer lap there are more of them
        (300.0, [300, 305]),
        (600.0, [600, 610]),
    ],
)
def test_the_seconds_are_as_far_apart_as_the_laps_need(best, seconds):
    view = lap_pace([_row(1, 1, best, 1.029 * best, view=True)], "practice")
    assert [line.seconds for line in view.seconds] == seconds
    assert all(0.0 < line.down < 1.0 for line in view.seconds)


def test_ten_laps_are_drawn_however_many_are_told():
    view = lap_pace([_row(1, 1, *[60.0] * 25, view=True)], "practice")
    assert len(view.cars[0].lines[0]) == PACE_LAPS
    assert view.laps == ((0.0, "16"), (1.0, "25"))
