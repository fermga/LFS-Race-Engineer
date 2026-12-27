"""What each tyre did over the last whole laps: the figures the capture keeps of them."""

from __future__ import annotations

from lfs_telemetry.telemetry.lap_averages import PACE_LAPS
from lfs_telemetry.telemetry.tyre_laps import TREND_LAPS, TyreLaps

_CORNERS = ("RL", "RR", "FL", "FR")  # as the capture reads them off the wire


def _wheels(grip: float | None = 0.5, air: float = 60.0, **own: tuple[float | None, float]):
    """The four wheels of a sample: all alike, but those given by their corner."""
    return [(corner, *own.get(corner, (grip, air))) for corner in _CORNERS]


def _lap(laps: TyreLaps, index: int, number: int | None, *sectors, whole: bool = True) -> None:
    """Drive the lap *index* with these samples in each sector, and seal it as *number*."""
    laps.begin(index)
    for sector, samples in enumerate(sectors):
        for wheels in samples:
            laps.take(index, sector, wheels)
    laps.close(index, whole=whole)
    laps.seal(index, number)


def test_a_lap_is_the_grip_each_tyre_kept_in_hand_and_its_air_in_each_sector():
    laps = TyreLaps()
    assert laps.summary() is None
    _lap(
        laps,
        4,
        7,
        [_wheels(FL=(0.8, 50.0)), _wheels(FL=(0.6, 52.0))],
        [_wheels(0.25, 70.0, FL=(0.1, 61.0), RR=(None, 90.0))],
    )
    (lap,) = laps.summary()["laps"]
    assert lap["lap"] == 7
    # Over the whole lap, and only while the wheel was on the ground.
    assert lap["grip_pct"] == {"FL": 50.0, "FR": 41.7, "RL": 41.7, "RR": 50.0}
    # Its air counts in the air too.
    assert lap["sectors_c"] == [
        {"FL": 51.0, "FR": 60.0, "RL": 60.0, "RR": 60.0},
        {"FL": 61.0, "FR": 70.0, "RL": 70.0, "RR": 90.0},
    ]
    assert list(lap["grip_pct"]) == ["FL", "FR", "RL", "RR"]


def test_a_sample_of_no_sector_is_not_taken():
    """The sectors are counted from 0: a sample before the first one is nobody's."""
    laps = TyreLaps()
    laps.begin(1)
    laps.take(1, -1, _wheels(0.9, 99.0))
    laps.take(1, 0, _wheels(0.5, 60.0))
    laps.take(1, -1, _wheels(0.9, 99.0))
    laps.close(1, whole=True)
    laps.seal(1, 3)
    (lap,) = laps.summary()["laps"]
    assert lap["grip_pct"] == dict.fromkeys(("FL", "FR", "RL", "RR"), 50.0)
    assert lap["sectors_c"] == [dict.fromkeys(("FL", "FR", "RL", "RR"), 60.0)]


def test_only_a_whole_lap_that_lfs_counted_is_kept():
    laps = TyreLaps()
    one = [[_wheels()]]
    _lap(laps, 0, 5, *one, whole=False)  # it began on the way out of the pits
    _lap(laps, 1, None, *one)  # LFS gave it no number
    _lap(laps, 2, 0, *one)
    laps.seal(9, 6)  # a lap that was never driven
    laps.take(9, 0, _wheels())  # nor begun
    assert laps.summary() is None
    # A sector without a reading, or a tyre that never touched the ground: no figures.
    laps.begin(3)
    laps.take(3, 0, _wheels())
    laps.take(3, 2, _wheels())
    laps.close(3, whole=True)
    laps.seal(3, 6)
    _lap(laps, 4, 7, [_wheels(RL=(None, 60.0))])
    assert laps.summary() is None
    _lap(laps, 5, 8, *one)
    assert [lap["lap"] for lap in laps.summary()["laps"]] == [8]


def test_two_laps_are_open_at_once_as_the_car_crosses_the_line():
    laps = TyreLaps()
    laps.begin(0)
    laps.take(0, 0, _wheels(0.2))
    laps.begin(1)  # the crossing sample begins the next lap first
    laps.take(1, 0, _wheels(0.9))
    laps.close(0, whole=True)
    laps.take(1, 0, _wheels(0.7))
    laps.seal(0, 3)
    laps.close(1, whole=True)
    laps.seal(1, 4)
    assert [(lap["lap"], lap["grip_pct"]["FL"]) for lap in laps.summary()["laps"]] == [
        (3, 20.0),
        (4, 80.0),
    ]


def test_the_laps_kept_are_those_of_the_picture_of_the_pace_and_no_more():
    assert TREND_LAPS == PACE_LAPS
    laps = TyreLaps()
    for n in range(TREND_LAPS + 3):
        _lap(laps, n, n + 1, [_wheels(n / 100)])
    kept = laps.summary()["laps"]
    assert [lap["lap"] for lap in kept] == list(range(4, TREND_LAPS + 4))
    # What is handed out is a copy: whoever reads it cannot change what is kept.
    kept[0]["lap"] = 99
    assert laps.summary()["laps"][0]["lap"] == 4


def test_a_stop_leaves_a_hole_and_another_run_starts_again():
    laps = TyreLaps()
    one = [[_wheels()]]
    _lap(laps, 0, 3, *one)
    # A lap with a visit to the pits in it: the capture closes it as not whole,
    # and LFS counts it all the same.
    laps.begin(1)
    laps.take(1, 0, _wheels())
    laps.close(1, whole=False)
    laps.seal(1, 4)
    assert [lap["lap"] for lap in laps.summary()["laps"]] == [3]
    _lap(laps, 3, 6, *one)
    assert [lap["lap"] for lap in laps.summary()["laps"]] == [3, 6]
    # LFS counts from one again out of the garage: those laps are of another run.
    _lap(laps, 4, 1, *one)
    assert [lap["lap"] for lap in laps.summary()["laps"]] == [1]
    # Another driver takes the car as a lap ends: neither that lap, which waits
    # for its number, nor the one under way are his.
    laps.begin(5)
    laps.take(5, 0, _wheels())
    laps.begin(6)
    laps.close(5, whole=True)
    laps.take(6, 0, _wheels())
    laps.reset()
    assert laps.summary() is None
    laps.seal(5, 2)
    laps.close(6, whole=True)
    laps.seal(6, 3)
    assert laps.summary() is None
