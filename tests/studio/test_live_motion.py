"""The layers move with the screen: one beat for all, and what is drawn on it."""

from __future__ import annotations

import json
import os
import sys
from itertools import pairwise
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QWidget

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.widgets import _beat, live_data_source
from lfs_telemetry.studio.widgets._beat import MOST_A_SECOND, TIMER_MS, Beat, EvenTime
from lfs_telemetry.studio.widgets.live_data_source import (
    CAR_AHEAD_S,
    SNAPSHOT_AHEAD_S,
    LiveDataSource,
)
from lfs_telemetry.studio.widgets.live_modules._example import ExampleSource
from lfs_telemetry.studio.widgets.live_modules._glide import MOST_S, Glide
from lfs_telemetry.studio.widgets.live_modules._pose import Pose, fine_pose, row_pose
from lfs_telemetry.studio.widgets.live_tab import _MODULES
from lfs_telemetry.telemetry.car_now import CarNow
from tests.studio._live_fixtures import (
    ManualClock,
    dispose,
    go_stale,
    next_picture,
    real_snapshot,
    show,
)


@pytest.fixture(scope="module", autouse=True)
def qapp():
    return create_app([sys.argv[0]])


# ----- When the screen is refreshed ------------------------------------------


@pytest.mark.parametrize("rate", [60.0, 144.0])
def test_the_refreshes_are_even_however_late_we_hear_of_them(rate):
    even, late = EvenTime(), [0.0, 2.1, 0.4, 3.0, 0.1, 1.2, 0.0, 2.6, 0.3]
    at = [even.heard(90.0 + n / rate + late[n % 9] / 1000.0) for n in range(300)]
    assert even.period == pytest.approx(1.0 / rate, rel=0.01)
    assert even.number == 299
    apart = [b - a for a, b in pairwise(at[100:])]
    assert max(apart) - min(apart) < 0.0007  # they are heard up to 3 ms late


def test_a_refresh_that_was_not_heard_of_is_counted_and_a_silence_starts_again():
    even = EvenTime()
    for n in (0, 1, 2, 3, 6):
        even.heard(10.0 + n / 60.0)
    assert even.number == 6 and even.period == pytest.approx(1.0 / 60.0)
    assert even.heard(12.0) == 12.0 and even.number == 0


class _Screen:
    """A screen of *rate* refreshes a second, on a clock of its own."""

    def __init__(self, rate: float, *, refreshes: int = 600, broken: bool = False) -> None:
        self.clock = ManualClock(20.0)
        self.asked: list[float] = []
        self.watch = _beat._Watch(self._ask, 1)
        self.busy = False
        self._period, self._left, self._broken = 1.0 / rate, refreshes, broken

    def _ask(self, at: float) -> None:
        self.asked.append(at)
        self.watch.due = self.busy

    def wait(self) -> int:
        self._left -= 1
        if self._left <= 0:
            self.watch.stop()
        self.clock.now += self._period
        return int(self._broken)

    def run(self) -> list[float]:
        _beat._watch_screen(self.wait, self.clock, self.watch)
        return self.asked

    def rate(self) -> float:
        return (len(self.asked) - 1) / (self.asked[-1] - self.asked[0])


@pytest.mark.parametrize(
    ("rate", "pictures"),
    [(50.0, 50.0), (60.0, 60.0), (75.0, 75.0), (120.0, 60.0), (144.0, 72.0), (240.0, 60.0)],
)
def test_there_is_a_picture_for_each_refresh_or_for_one_in_so_many(rate, pictures):
    screen = _Screen(rate)
    at = screen.run()
    assert screen.rate() == pytest.approx(pictures, rel=0.01)
    assert screen.rate() <= MOST_A_SECOND * 1.01
    apart = [b - a for a, b in pairwise(at[len(at) // 2 :])]  # it knows the screen by then
    assert max(apart) - min(apart) < 1e-6


def test_no_picture_is_asked_for_while_the_last_one_waits():
    screen = _Screen(60.0)
    screen.busy = True
    assert len(screen.run()) == 1


def test_a_wait_that_does_not_wait_does_not_take_a_processor(monkeypatch):
    """Windows does not wait when it has nothing to show."""
    screen = _Screen(1e6, refreshes=100)
    slept: list[float] = []

    def sleep(seconds: float) -> None:
        slept.append(seconds)
        screen.clock.now += seconds

    monkeypatch.setattr(_beat, "time", SimpleNamespace(sleep=sleep, perf_counter=screen.clock))
    screen.run()
    assert len(slept) == 100 and set(slept) == {TIMER_MS / 1000.0}
    assert screen.rate() == pytest.approx(1000.0 / TIMER_MS, rel=0.02)


def test_a_screen_that_cannot_be_followed_is_left_to_the_timer():
    screen = _Screen(60.0, broken=True)
    assert screen.run() == [] and screen.watch.failed


# ----- The beat --------------------------------------------------------------


class _Layers:
    """What is called for each picture, and how long it takes to draw."""

    def __init__(self, monkeypatch, *, screen=None) -> None:
        self.clock, self.work = ManualClock(40.0), 0.0
        self.at: list[float] = []
        shared = SimpleNamespace(perf_counter=self.clock, sleep=lambda _s: None)
        monkeypatch.setattr(_beat, "time", shared)
        # The thread that waits for the screen is told apart in the tests above.
        monkeypatch.setattr(
            _beat.threading, "Thread", lambda **_kw: SimpleNamespace(start=lambda: None)
        )
        self.beat = Beat(self._draw, clock=self.clock, screen=lambda: screen)

    def _draw(self) -> None:
        self.at.append(self.beat.at)
        self.clock.now += self.work

    def pictures(self, number: int) -> None:
        for _picture in range(number):
            due = self.clock.now + self.beat._timer.interval() / 1000.0
            self.beat._on_timer()
            self.clock.now = max(due, self.clock.now)


@pytest.fixture()
def layers(monkeypatch):
    made = _Layers(monkeypatch)
    yield made
    made.beat.run(False)


def test_without_a_screen_to_follow_a_timer_gives_the_beat(layers):
    beat = layers.beat
    assert not beat.is_running
    beat.run(True)
    assert beat.is_running and beat._timer.interval() == TIMER_MS
    layers.pictures(3)
    assert layers.at == pytest.approx([40.0, 40.016, 40.032])
    beat.run(False)
    assert not beat.is_running


def test_a_picture_is_of_the_moment_in_which_it_will_be_seen(monkeypatch):
    layers = _Layers(monkeypatch, screen=lambda: 0)
    beat = layers.beat
    beat.run(True)
    watch = beat._watch
    watch.tell(40.0167)
    assert watch.due and not layers.at  # asked for by the thread, drawn by this one
    beat._on_heard(40.0167)
    assert layers.at == [40.0167] and not watch.due
    # While the screen speaks the timer has nothing to say.
    layers.clock.now = 40.05
    beat._on_timer()
    assert len(layers.at) == 1
    # It is off, or locked.
    layers.clock.now = 40.2
    beat._on_timer()
    assert layers.at[1:] == [40.2]
    beat.run(False)
    beat._on_heard(40.21)  # it was on its way
    assert len(layers.at) == 2 and not watch.wanted


def test_the_timer_goes_on_when_windows_cannot_say_when_it_refreshes(monkeypatch):
    layers = _Layers(monkeypatch, screen=lambda: 0)
    layers.beat.run(True)
    assert layers.beat._timer.interval() > TIMER_MS
    layers.beat._watch.failed = True
    layers.clock.now += 0.016
    layers.pictures(2)
    assert layers.beat._timer.interval() == TIMER_MS and len(layers.at) == 2
    layers.beat.run(False)


def test_layers_that_take_too_long_get_fewer_pictures_until_they_do_not(layers):
    beat = layers.beat
    beat.run(True)
    layers.work = 0.012
    layers.pictures(200)
    assert beat.share == 2 and beat._timer.interval() == 2 * TIMER_MS
    layers.pictures(200)
    assert beat.share == 2  # in balance: neither more nor fewer
    layers.work = 0.090
    layers.pictures(300)
    assert beat.share == 4  # and never fewer than that
    layers.work = 0.001
    layers.pictures(300)
    assert beat.share == 1 and beat._timer.interval() == TIMER_MS


def test_what_the_layers_draw_out_of_the_beat_counts_too(layers):
    beat = layers.beat
    beat.run(True)
    for _picture in range(200):
        beat.note_work(0.012)
        layers.pictures(1)
    assert beat.share == 2


# ----- From one reading to the next ------------------------------------------


@pytest.mark.parametrize(
    ("damping_s", "every_s", "late_s"),
    [(0.04, 0.01, (0.0, 0.003, 0.001)), (MOST_S, 0.1, (0.0, 0.012, 0.004, 0.0, 0.009))],
)
def test_a_needle_goes_evenly_and_does_not_stop_between_the_readings(damping_s, every_s, late_s):
    glide, seen = Glide(damping_s), []
    for n in range(240):
        now = n / 60.0
        # What rises by 50 in a second, as it was when the last reading that has come was made.
        reading = max(
            50.0 * k * every_s
            for k in range(int(now / every_s) + 1)
            if k == 0 or k * every_s + late_s[k % len(late_s)] <= now
        )
        seen.append(glide.to(reading, now))
    steps = [60.0 * (b - a) for a, b in pairwise(seen[30:])]
    assert min(steps) > 0.5 * 50.0 and max(steps) < 1.6 * 50.0
    assert 50.0 * 239 / 60 - seen[-1] < 50.0 * (every_s + damping_s)


def test_a_needle_never_goes_past_its_reading_and_reaches_it():
    glide = Glide()
    glide.to(0.0, 1.0)
    seen = [glide.to(80.0, 1.0 + n / 60.0) for n in range(1, 12)]
    assert seen == sorted(seen) and max(seen) == 80.0
    assert seen[-1] == 80.0
    # On the way back it leaves from where it is.
    assert 0.0 < glide.to(0.0, 1.2) <= 80.0


def test_after_a_silence_a_needle_is_at_its_reading():
    glide = Glide()
    glide.to(10.0, 1.0)
    assert glide.to(90.0, 1.6) == 90.0


def test_a_car_goes_on_at_its_speed_and_in_its_turn():
    assert Pose(10.0, 20.0, 0.5).after(0.1) == Pose(10.0, 20.0, 0.5)
    ahead = Pose(0.0, 0.0, 0.0, vx=0.0, vy=40.0, turn=0.5).after(0.1)
    # In a turn to the left it ends up to the left of its line: 40 m/s, 80 m of radius.
    assert (ahead.x, ahead.y, ahead.heading) == (-0.1, 4.0, 0.05)
    assert not Pose(0, 0, 0, 0.05, 0.05).moves and Pose(0, 0, 0, 0.0, 0.2).moves


def test_the_pose_of_a_car_is_read_whole_or_not_at_all():
    told = {"x": 1, "y": 2, "heading_rad": 0.1, "vx_ms": 3, "vy_ms": 4, "yaw_rate": 0.2}
    assert fine_pose(told) == Pose(1.0, 2.0, 0.1, 3.0, 4.0, 0.2)
    for key in told:
        assert fine_pose({**told, key: None}) is None
    assert fine_pose(None) is None
    # InSim gives a car a place, and a capture of before said nothing else.
    row = {"x": 1.0, "y": 2.0, "heading_rad": 0.1}
    assert row_pose(row) == Pose(1.0, 2.0, 0.1, fine=False)
    assert row_pose({**row, "vx": 3, "vy": 4, "w": 0.2}) == Pose(1, 2, 0.1, 3, 4, 0.2, fine=False)
    assert row_pose({**row, "heading_rad": None}) is None


# ----- The reader --------------------------------------------------------------


@pytest.fixture()
def reader(tmp_path):
    """A reader somebody looks at, its clock, and the capture that writes its file."""
    clock = ManualClock(500.0)
    source = LiveDataSource(clock=clock)
    path, stamp = tmp_path / "live.json", iter(range(1, 10_000))

    def write(**changes) -> None:
        path.write_text(json.dumps(real_snapshot(**changes)), encoding="utf-8")
        os.utime(path, ns=(10**18 + 10**8 * next(stamp),) * 2)

    source.set_path(path)
    source.start()
    capture = CarNow(path)
    yield SimpleNamespace(source=source, clock=clock, write=write, capture=capture)
    capture.close()
    source.shutdown()


def _told(rpm: float, x: float = 3.0) -> dict:
    pose = {"x": x, "y": 4.0, "heading_rad": 0.1, "vx_ms": 5.0, "vy_ms": 6.0, "yaw_rate": 0.0}
    return {"view_rpm": rpm, "view_pose": pose}


def test_the_screen_is_followed_only_while_something_moves(reader):
    source, moved = reader.source, []
    assert source.is_running and not source._beat.is_running
    one, other = QWidget(), QWidget()
    source.set_mover(one, lambda: moved.append(1))
    source.set_mover(other, lambda: moved.append(2))
    assert source._beat.is_running
    next_picture(source, reader.clock)
    assert moved == [1, 2]
    source.set_mover(one, None)
    next_picture(source, reader.clock)
    assert moved == [1, 2, 2] and source._beat.is_running
    source.remove_viewer(other)
    assert not source._beat.is_running
    dispose(one, other)


def test_a_view_that_is_destroyed_while_it_moves_stops_the_beat(qapp, reader):
    import shiboken6

    source, view = reader.source, QWidget()
    source.add_viewer(view)
    source.set_mover(view, lambda: pytest.fail("called after its end"))
    shiboken6.delete(view)
    assert not source._beat.is_running and source.is_running


def test_the_file_is_looked_at_with_the_beat_and_not_twice(reader):
    source, view = reader.source, QWidget()
    reader.write()
    source._on_timer()  # what was there already
    reader.write(view_gear=3)
    source.set_mover(view, lambda: None)
    source._on_timer()
    assert source.reads == 0
    next_picture(source, reader.clock)
    assert source.reads == 1 and source.snapshot["view_gear"] == 3
    source.set_mover(view, None)
    reader.write(view_gear=4)
    source._on_timer()
    assert source.snapshot["view_gear"] == 4
    dispose(view)


def test_between_two_snapshots_the_reader_has_the_car_as_it_is_now(reader):
    source, clock, view = reader.source, reader.clock, QWidget()
    source.feed(real_snapshot(ts=80.0))
    source.set_mover(view, lambda: None)
    assert source.car == {}
    next_picture(source, clock)  # finds where it is told
    reader.capture.write(10_000, _told(7000.0))
    next_picture(source, clock)
    assert source.car["view_rpm"] == 7000.0 and source.car["view_gear"] is None
    assert source.pose_age_s == pytest.approx(0.0)
    # LFS's clock says when each one was, not the moment in which it came.
    reader.capture.write(10_020, _told(7100.0))
    clock.now += 0.012
    next_picture(source, clock, 0.020)
    assert source.car["view_rpm"] == 7100.0
    assert source.pose_age_s == pytest.approx(0.012)
    # A car that is not heard of goes on for a moment, and then only the snapshot counts.
    next_picture(source, clock, 0.15)
    assert source.car and source.pose_age_s == CAR_AHEAD_S
    next_picture(source, clock, 0.15)
    assert source.car == {}
    # Or at once, when the capture says that it is another one.
    reader.capture.write(10_400, _told(6000.0))
    next_picture(source, clock)
    assert source.car
    reader.capture.clear()
    next_picture(source, clock)
    assert source.car == {}
    dispose(view)


def test_without_memory_to_share_the_snapshots_remain(monkeypatch, reader):
    source, clock, view, asked = reader.source, reader.clock, QWidget(), []

    def refuse(path):
        asked.append(path)
        raise OSError("no memory")

    monkeypatch.setattr(live_data_source, "CarNow", refuse)
    source.feed(real_snapshot())
    source.set_mover(view, lambda: None)
    for _picture in range(6):
        next_picture(source, clock, 0.1)
    assert source.car == {} and len(asked) == 2  # it is asked for again, not all the time
    dispose(view)


@pytest.mark.parametrize(
    ("pace", "ages"),
    [(1.0, (0.03, 0.08, SNAPSHOT_AHEAD_S)), (0.5, (0.015, 0.04, 0.215)), (0.0, (0.0, 0.0, 0.0))],
)
def test_the_cars_go_on_from_the_moment_they_were_there_as_fast_as_the_game(reader, pace, ages):
    source, clock = reader.source, reader.clock
    source.feed(real_snapshot(ts=80.0, cars_age_s=0.03, game_pace=pace))
    seen = []
    for later in (0.0, 0.05, 0.4):
        clock.now = 500.0 + later
        seen.append(source.cars_age_s)
    assert seen == pytest.approx(ages)
    # The clock of the capture says when a snapshot that comes late was made.
    clock.now = 500.55
    source.feed(real_snapshot(ts=80.52, cars_age_s=0.0, game_pace=pace))
    assert source.cars_age_s == pytest.approx(0.03 * pace)


def test_a_snapshot_of_before_has_no_age(reader):
    old = real_snapshot()
    old.pop("ts")
    reader.source.feed(old)
    assert reader.source.cars_age_s == 0.0 and reader.source.pose_age_s == 0.0


# ----- The windows --------------------------------------------------------------

#: A car on the road, at speed, with everything that a layer can show in movement.
_DRIVEN = {
    "view_speed_kmh": 143.0,
    "view_rpm": 6000.0,
    "view_throttle": 0.6,
    "delta_vs_best_ms": 250,
    "speed_delta_kmh_vs_best": 4.0,
}


def _driven(**changes) -> dict:
    snap = real_snapshot(track="BL1", **{**_DRIVEN, **changes})
    snap["cars"][0].update(x=2.0, y=9.0, d=9.2, vx=0.0, vy=4.0, w=0.0)
    for row in snap["standings"]:
        row.update(heading_rad=0.4, vx=-15.0, vy=36.0, w=0.1)
    return snap


_MOVING = {
    "delta": {"delta_vs_best_ms": 900},
    "delta_dial": {"delta_vs_best_ms": 900},
    "speed_delta": {"speed_delta_kmh_vs_best": 12.0},
    "speed_delta_dial": {"speed_delta_kmh_vs_best": 12.0},
    "rpm_dial": {"view_rpm": 6800.0},
    "speed_dial": {"view_speed_kmh": 180.0},
    "controls": {"view_throttle": 0.1},
    "gmeter": {"view_accel_lat_ms2": 12.0},
}


def _window(mid: str, source):
    return next(factory for name, _label, factory in _MODULES if name == mid)(source, 0.85)


def _on_screen(qapp, mid: str, source):
    win = show(_window(mid, source))
    qapp.processEvents()  # the first picture of a window is made then
    return win


@pytest.mark.parametrize("mid", sorted(_MOVING))
def test_an_instrument_goes_to_its_reading_and_then_rests(qapp, mid):
    clock = ManualClock()
    source = LiveDataSource(clock=clock)
    win = _on_screen(qapp, mid, source)
    try:
        source.feed(_driven())
        for _picture in range(12):
            next_picture(source, clock)
        source.feed(_driven(**_MOVING[mid]))
        before, pictures = win.paint_count, []
        for _picture in range(6):
            next_picture(source, clock)
            pictures.append(win._shown_state)
        assert win.paint_count - before >= 4, "it goes there in more than one step"
        assert len({repr(state) for state in pictures}) >= 4
        for _picture in range(20):
            next_picture(source, clock)
        still = win.paint_count
        for _picture in range(20):
            next_picture(source, clock)
        assert win.paint_count == still, "nothing changes, nothing is drawn"
    finally:
        dispose(win)


@pytest.mark.parametrize("mid", ["radar", "track_map", "theoretical_line"])
def test_what_moves_on_the_road_goes_on_between_two_snapshots(qapp, mid):
    clock = ManualClock()
    source = LiveDataSource(clock=clock)
    win = _on_screen(qapp, mid, source)
    try:
        source.feed(_driven())
        if mid == "track_map":
            win.zoom(12)
        next_picture(source, clock)
        before, pictures = win.paint_count, []
        for _picture in range(6):
            next_picture(source, clock)
            pictures.append(repr(win._shown_state))
        assert win.paint_count - before == len(set(pictures)) == 6
    finally:
        dispose(win)


@pytest.mark.parametrize("mid", [mid for mid, _label, _factory in _MODULES])
def test_no_window_asks_for_pictures_that_nobody_would_see(mid):
    clock = ManualClock()
    source = LiveDataSource(clock=clock)
    win = show(_window(mid, source))
    example = _window(mid, ExampleSource(mid))
    try:
        source.feed(_driven())
        go_stale(source, clock)
        assert not source._beat.is_running and win.is_stale
        source.feed(_driven(view_pit_limiter=True))
        win.hide()
        assert not source._beat.is_running
        example._apply_snapshot(example._source.snapshot)
        assert not example._in_step
    finally:
        dispose(win, example)
