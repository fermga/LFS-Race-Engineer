"""The completed record and the next attempt are independent."""

import pytest

from lfs_telemetry.telemetry.timing_marks import TimingMarks, timing_marks


def test_pole_follows_classification_order_on_a_tie_without_assigning_it_to_an_untimed_leader():
    rows = [
        {"best_lap_ms": 0},
        {"best_lap_ms": 60000, "last_lap_ms": 60300},
        {"best_lap_ms": 60000, "last_lap_ms": 60000},
        {"best_lap_ms": 60400, "last_lap_ms": 60400},
    ]
    assert timing_marks(rows, "qualifying") == [
        TimingMarks(),
        TimingMarks("fastest", "bad"),
        TimingMarks("", "pb"),
        TimingMarks("", "pb"),
    ]
    for mode in ("practice", "race"):
        assert timing_marks(rows, mode)[2] == TimingMarks("fastest", "fastest")


@pytest.mark.parametrize(
    ("current", "expected"),
    [
        ([19900], "pb"),
        ([19900, 20200], "bad"),
        ([19900, 20100], ""),
        ([19900, 20200, 18900], ""),
        ([0], ""),
        ([True], ""),
        ([19500, None], ""),
    ],
)
def test_progress_compares_the_cumulative_time_at_the_same_split(current, expected):
    row = {
        "best_lap_ms": 60000,
        "best_lap_sectors_ms": [20000, 20000, 20000],
        "current_sectors_ms": current,
    }
    assert timing_marks([row], "race", sectors=3) == [TimingMarks("fastest", "", expected)]
    assert not timing_marks([row], "race", sectors=2)[0].progress
    row["best_lap_ms"] = 59800
    assert not timing_marks([row], "race", sectors=3)[0].progress


@pytest.mark.parametrize("flag", ["in_pit", "finished", "retired", "off_path"])
def test_an_interrupted_lap_keeps_the_record_but_drops_the_progress_bar(flag):
    row = {
        "best_lap_ms": 60000,
        "best_lap_sectors_ms": [20000, 40000],
        "current_sectors_ms": [19500],
        flag: True,
    }
    assert timing_marks([row], "race", sectors=2) == [TimingMarks("fastest")]
