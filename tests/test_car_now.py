"""The car as it is right now, between two programs that do not wait for each other."""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from lfs_telemetry.telemetry import car_now
from lfs_telemetry.telemetry.car_now import CarNow

_VALUES = {
    "view_speed_kmh": 143.2,
    "view_rpm": 7300.0,
    "view_gear": 4,
    "view_throttle": 1.0,
    "view_brake": 0.0,
    "view_clutch": 0.0,
    "view_steer_deg": -2.5,
    "view_accel_lat_ms2": 9.81,
    "view_accel_lon_ms2": -0.25,
    "view_pose": {
        "x": 12.34,
        "y": -56.78,
        "heading_rad": 0.4,
        "vx_ms": -15.5,
        "vy_ms": 36.6,
        "yaw_rate": 0.1,
    },
}


@pytest.fixture(params=["shared", "file"])
def ends(request, tmp_path, monkeypatch):
    """The end that writes and the one that reads, by the two ways there are."""
    if request.param == "file":
        monkeypatch.setattr(car_now, "sys", SimpleNamespace(platform="linux"))
    live_file = tmp_path / "session" / "live.json"
    both = CarNow(live_file), CarNow(live_file)
    yield both
    for end in both:
        end.close()


def test_what_the_capture_writes_is_read_once_and_whole(ends):
    capture, view = ends
    assert view.read() is None
    capture.write(5_000, _VALUES)
    assert view.read() == (5_000, _VALUES)
    assert view.read() is None  # nothing new since
    capture.write(5_010, _VALUES)
    assert view.read() == (5_010, _VALUES)


def test_only_the_newest_one_is_there(ends):
    capture, view = ends
    for n in range(5):
        capture.write(5_000 + 10 * n, _VALUES | {"view_rpm": 7000.0 + n})
    time_ms, values = view.read()
    assert (time_ms, values["view_rpm"]) == (5_040, 7004.0)
    assert view.read() is None


def test_what_is_not_known_stays_so(ends):
    capture, view = ends
    capture.write(1, {"view_rpm": 900.0, "view_pose": {**_VALUES["view_pose"], "x": None}})
    _time_ms, values = view.read()
    assert set(values) == set(_VALUES)
    assert values.pop("view_rpm") == 900.0
    assert set(values.values()) == {None}  # half a pose is no pose


def test_without_a_car_there_are_no_values(ends):
    capture, view = ends
    capture.write(5_000, _VALUES)
    capture.clear()
    assert view.read() == (0, {})


def test_a_record_caught_in_the_middle_does_not_count(ends):
    capture, view = ends
    capture.write(5_000, _VALUES)
    view.read()
    capture.write(5_010, _VALUES | {"view_rpm": 7310.0})
    whole = view._memory[:]
    view._memory[60:68] = bytes(8)
    assert view.read() is None
    view._memory[:] = whole
    assert view.read()[0] == 5_010


def test_what_an_older_capture_left_is_not_the_car_right_now(ends, tmp_path):
    capture, _view = ends
    capture.write(5_000, _VALUES)
    late = CarNow(tmp_path / "session" / "live.json")
    try:
        assert late.read() is None
        capture.write(5_010, _VALUES)
        assert late.read() == (5_010, _VALUES)
    finally:
        late.close()


def test_the_clock_of_lfs_can_go_round(ends):
    capture, view = ends
    capture.write(2**32 + 7, _VALUES)
    assert view.read()[0] == 7


def test_two_captures_do_not_write_over_each_other(tmp_path):
    one, other = CarNow(tmp_path / "a.json"), CarNow(tmp_path / "b.json")
    try:
        one.write(5_000, _VALUES)
        assert other.read() is None
    finally:
        one.close()
        other.close()


@pytest.mark.skipif(sys.platform != "win32", reason="elsewhere the memory is that of a file")
def test_on_windows_it_leaves_nothing_on_the_disk(tmp_path):
    capture = CarNow(tmp_path / "session" / "live.json")
    capture.write(5_000, _VALUES)
    capture.close()
    assert not any(tmp_path.iterdir())
