"""One owner for the x-axis kind, and a replay that runs on it (ERR-26).

The kind (distance or time) used to live in four objects that only heard
of changes: with "time" restored from the settings the charts were on
seconds while the map, the elevation dock and the status bar still read
the cursor as metres.
"""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import numpy as np
import pytest

PySide6 = pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QMessageBox  # noqa: E402

from lfs_telemetry import lfs_paths  # noqa: E402
from lfs_telemetry.studio.app import create_app  # noqa: E402
from lfs_telemetry.studio.main_window import MainWindow  # noqa: E402
from lfs_telemetry.studio.signals import AXIS_DISTANCE, AXIS_KINDS, AXIS_TIME, SignalBus  # noqa: E402
from lfs_telemetry.studio.widgets import track_elevation_dock as elevation_module  # noqa: E402
from lfs_telemetry.studio.widgets.track_elevation_dock import TrackElevationDock  # noqa: E402
from lfs_telemetry.studio.widgets.track_map_dock import TrackMapDock  # noqa: E402
from lfs_telemetry.telemetry.track.loader import load_track_geometry  # noqa: E402
from tests.studio._dock_fixtures import (  # noqa: E402
    StubLoader,
    deliver,
    make_lap,
    make_track,
    no_lfs_on_this_machine,
)
from tests.studio._workbook_fixtures import dispose  # noqa: E402

RADIUS = 100.0
LAP = 2.0 * math.pi * RADIUS
SPEED = 40.0  # m/s of every synthetic lap


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


# ---------------------------------------------------------------------------
# The owner
# ---------------------------------------------------------------------------


def test_bus_holds_the_kind_and_tells_on_change_only(qapp):
    bus = SignalBus()
    heard: list[str] = []
    bus.x_axis_changed.connect(heard.append)
    assert bus.x_axis_kind() == AXIS_DISTANCE
    assert AXIS_KINDS == ("distance", "time")
    bus.set_x_axis_kind(AXIS_DISTANCE)
    assert heard == []
    bus.set_x_axis_kind(AXIS_TIME)
    bus.set_x_axis_kind(AXIS_TIME)
    assert heard == ["time"] and bus.x_axis_kind() == AXIS_TIME
    # At start-up the window announces the restored kind, changed or not.
    bus.set_x_axis_kind(AXIS_TIME, announce=True)
    assert heard == ["time", "time"]


def test_listener_already_sees_the_new_kind_when_it_is_told(qapp):
    bus = SignalBus()
    seen: list[tuple[str, str]] = []
    bus.x_axis_changed.connect(lambda kind: seen.append((kind, bus.x_axis_kind())))
    bus.set_x_axis_kind(AXIS_TIME)
    bus.x_axis_changed.emit(AXIS_DISTANCE)  # a widget that emits the signal itself
    assert seen == [("time", "time"), ("distance", "distance")]
    assert bus.x_axis_kind() == AXIS_DISTANCE


def test_unknown_kind_is_refused(qapp, caplog):
    bus = SignalBus()
    heard: list[str] = []
    bus.x_axis_changed.connect(heard.append)
    with caplog.at_level("WARNING"):
        bus.set_x_axis_kind("laps")
        bus.x_axis_changed.emit("furlongs")
    assert bus.x_axis_kind() == AXIS_DISTANCE
    assert heard == ["furlongs"]  # the stray emission went out, the owner did not take it
    assert len([r for r in caplog.records if "kind" in r.getMessage()]) == 2


# ---------------------------------------------------------------------------
# The whole window
# ---------------------------------------------------------------------------


@pytest.fixture
def window_with(qapp, tmp_path: Path, monkeypatch):
    """Build the main window with a given kind saved in the settings."""
    built: list[MainWindow] = []

    def build(saved_kind: str | None) -> MainWindow:
        if saved_kind is not None:
            lfs_paths.settings().setValue("workbooktab/axis_kind", saved_kind)
        workspace = tmp_path / f"captures{len(built)}"
        workspace.mkdir()
        win = MainWindow(workspace)
        built.append(win)
        return win

    yield build
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Discard)
    for win in built:
        win.close()


@pytest.mark.parametrize("saved", ["time", "distance", None])
def test_every_dock_is_on_the_saved_kind_after_building_the_window(window_with, saved):
    """With "time" saved, the docks and the status bar used to stay on metres."""
    win = window_with(saved)
    expected = saved or "distance"
    assert win._charts.axis_kind() == expected
    assert win._signals.x_axis_kind() == expected
    assert win._track_map._axis_kind == expected
    assert win._track_elev._axis_kind == expected
    win._signals.cursor_moved.emit(45.0)
    unit = "s" if expected == "time" else "m"
    assert win._cursor_label.text() == f"x = 45.00 {unit}"


def test_changing_the_kind_anywhere_reaches_everyone(window_with):
    win = window_with("distance")
    combo = win._charts._axis_combo
    combo.setCurrentIndex(combo.findData("time"))  # the user picks Time in the toolbar
    assert win._signals.x_axis_kind() == "time"
    assert win._track_map._axis_kind == "time" and win._track_elev._axis_kind == "time"
    win._signals.cursor_moved.emit(3.0)
    assert win._cursor_label.text().endswith(" s")
    # ... and the other way: set on the bus, the toolbar follows.
    win._signals.set_x_axis_kind("distance")
    assert combo.currentData() == "distance"
    assert win._charts.axis_kind() == "distance"
    assert win._track_map._axis_kind == "distance"


# ---------------------------------------------------------------------------
# The docks read the cursor in the kind in force
# ---------------------------------------------------------------------------


@pytest.fixture
def docks(qapp, tmp_path: Path, monkeypatch):
    """Both docks on one bus, with a ring track they know the geometry of."""
    no_lfs_on_this_machine(monkeypatch)
    track = make_track(
        tmp_path,
        "XX1",
        radius=RADIUS,
        n_nodes=120,
        finish_node=30,
        height=lambda a: 5.0 * np.sin(a),
    )
    monkeypatch.setattr(
        elevation_module,
        "cached_track_geometry",
        lambda name: load_track_geometry(name, path=track.table_path),
    )
    bus, loader = SignalBus(), StubLoader()
    map_dock = TrackMapDock(loader, bus)
    elevation_dock = TrackElevationDock(loader, bus)
    yield track, bus, loader, map_dock, elevation_dock
    dispose(map_dock)
    dispose(elevation_dock)


def test_cursor_of_45_is_45_seconds_on_the_time_axis(docks):
    """It was read as 45 m: the dot sat at the start of the lap."""
    track, bus, loader, map_dock, elevation_dock = docks
    lap = make_lap(track, start_m=-40.0, length_m=LAP + 40.0)  # 40 m/s from 40 m before the line
    deliver(bus, loader, [lap])
    bus.set_x_axis_kind(AXIS_TIME)
    bus.cursor_moved.emit(10.0)
    where = -40.0 + SPEED * 10.0  # 360 m after the line
    here = track.at(where)[0]
    assert map_dock._dot.position() == pytest.approx((here[0], here[1]), abs=0.02)
    x, z = elevation_dock._dot.position()
    # The elevation plot still runs along lap position, and its dot rides
    # on the profile of the track that is drawn there.
    assert x == pytest.approx(where, abs=0.01)
    assert z == pytest.approx(here[2], abs=0.02)
    # The same number on the distance axis is 10 m after the line.
    bus.set_x_axis_kind(AXIS_DISTANCE)
    assert not map_dock._dot.isVisible() and not elevation_dock._dot.isVisible()
    bus.cursor_moved.emit(10.0)
    here = track.at(10.0)[0]
    assert map_dock._dot.position() == pytest.approx((here[0], here[1]), abs=0.02)
    assert elevation_dock._dot.position()[0] == pytest.approx(10.0, abs=0.01)


def test_dock_built_after_the_kind_was_set_is_on_it(qapp):
    """No copy to fall out of step: a late listener asks the owner."""
    bus = SignalBus()
    bus.set_x_axis_kind(AXIS_TIME)
    dock = TrackMapDock(StubLoader(), bus)
    try:
        assert dock._axis_kind == AXIS_TIME
    finally:
        dispose(dock)


def test_lap_without_position_follows_a_time_cursor(docks):
    track, bus, loader, map_dock, _elevation = docks
    lap = make_lap(track, "basic.csv", ruler=False)
    lap.raw = lap.raw.drop(columns=["current_lap_dist_m"])
    deliver(bus, loader, [lap])
    bus.cursor_moved.emit(100.0)  # metres: the lap has none
    assert not map_dock._dot.isVisible()
    bus.set_x_axis_kind(AXIS_TIME)
    bus.cursor_moved.emit(2.0)
    here = track.at(SPEED * 2.0)[0]
    assert map_dock._dot.position() == pytest.approx((here[0], here[1]), abs=0.02)


# ---------------------------------------------------------------------------
# Replay
# ---------------------------------------------------------------------------


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def replay(docks):
    track, bus, loader, map_dock, _elevation = docks
    clock = FakeClock()
    map_dock._clock = clock
    cursor: list[float] = []
    kinds: list[str] = []
    bus.cursor_moved.connect(cursor.append)
    bus.x_axis_changed.connect(kinds.append)
    return track, bus, loader, map_dock, clock, cursor, kinds


@pytest.mark.parametrize("kind", [AXIS_TIME, AXIS_DISTANCE])
def test_replay_runs_on_the_axis_in_force_and_never_changes_it(replay, kind):
    """It used to switch everything to distance, with the charts not listening."""
    track, bus, loader, dock, clock, cursor, kinds = replay
    bus.set_x_axis_kind(kind)
    kinds.clear()
    lap = make_lap(track, start_m=-40.0, length_m=LAP + 40.0)
    deliver(bus, loader, [lap])
    dock._on_play_pause()
    clock.advance(0.1)
    dock._on_playback_tick()
    assert cursor, "the replay sent no cursor"
    dock._on_scrub_changed(dock._scrub_slider.maximum() // 2)
    dock._on_skip_forward()
    dock._on_skip_back()
    dock._on_play_pause()
    dock._on_stop()
    assert kinds == [], "the replay changed the x-axis kind"
    assert bus.x_axis_kind() == kind


def test_replay_sends_seconds_on_the_time_axis_and_lap_position_on_the_distance_axis(replay):
    track, bus, loader, dock, clock, cursor, _kinds = replay
    lap = make_lap(track, start_m=-40.0, length_m=LAP + 40.0)
    deliver(bus, loader, [lap])
    dock._on_play_pause()
    assert cursor[-1] == pytest.approx(-40.0)  # the lap starts 40 m before the line
    for _ in range(8):
        clock.advance(0.2)
        dock._on_playback_tick()
    assert dock._playback_t_s == pytest.approx(1.6)
    assert cursor[-1] == pytest.approx(-40.0 + SPEED * 1.6, abs=1e-6)
    # The position never wraps at the line: it runs on from -40 m.
    assert np.all(np.diff(cursor) > 0)
    here = track.at(cursor[-1])[0]
    assert dock._dot.position() == pytest.approx((here[0], here[1]), abs=0.02)
    # Same moment, other unit: said again at once when the kind changes.
    bus.set_x_axis_kind(AXIS_TIME)
    assert cursor[-1] == pytest.approx(1.6)
    assert dock._dot.position() == pytest.approx((here[0], here[1]), abs=0.02)
    clock.advance(0.2)
    dock._on_playback_tick()
    assert cursor[-1] == pytest.approx(1.8)
    dock._on_stop()


def test_replay_advances_by_the_time_that_really_passed(replay):
    """Not by the timer's 33 ms: late ticks made "1.0x" slower than real time."""
    track, bus, loader, dock, clock, _cursor, _kinds = replay
    deliver(bus, loader, [make_lap(track)])
    assert dock._playback_timer.interval() == 33
    dock._on_play_pause()
    clock.advance(0.100)  # a tick three times later than the nominal interval
    dock._on_playback_tick()
    assert dock._playback_t_s == pytest.approx(0.100)
    dock._on_faster()  # 2x
    clock.advance(0.050)
    dock._on_playback_tick()
    assert dock._playback_t_s == pytest.approx(0.200)
    # A long stall does not make the lap jump.
    clock.advance(30.0)
    dock._on_playback_tick()
    assert dock._playback_t_s == pytest.approx(0.200 + 0.25 * 2.0)
    # A pause is not time gone by.
    dock._on_play_pause()
    clock.advance(60.0)
    dock._on_play_pause()
    clock.advance(0.010)
    dock._on_playback_tick()
    assert dock._playback_t_s == pytest.approx(0.700 + 0.020)
    dock._on_stop()


def test_replay_of_a_lap_without_position_moves_the_map_only(replay):
    track, bus, loader, dock, clock, cursor, _kinds = replay
    lap = make_lap(track, "basic.csv", ruler=False)
    lap.raw = lap.raw.drop(columns=["current_lap_dist_m"])
    deliver(bus, loader, [lap])
    assert dock._btn_play.isEnabled()
    dock._on_play_pause()
    clock.advance(0.2)
    dock._on_playback_tick()
    assert cursor == [], "metres that do not exist must not go out on the bus"
    here = track.at(SPEED * 0.2)[0]
    assert dock._dot.position() == pytest.approx((here[0], here[1]), abs=0.02)
    bus.set_x_axis_kind(AXIS_TIME)  # on the time axis it can be followed by all
    assert cursor[-1] == pytest.approx(0.2)
    dock._on_stop()


def test_ghost_laps_start_from_the_same_place_on_the_lap(replay):
    """One file starts on the grid, the other 5 m after the line."""
    track, bus, loader, dock, clock, _cursor, _kinds = replay
    from_grid = make_lap(track, "race_lap1.csv", start_m=-40.0, length_m=LAP + 40.0)
    flying = make_lap(track, "flying.csv", start_m=5.0)
    deliver(bus, loader, [from_grid, flying])
    dock._on_play_pause()
    ghost = dock._ghost_dots[flying.source_path]
    # The anchor needs 45 m (1.125 s) to reach the place where the other file begins.
    assert dock._ghost_lead_s[flying.source_path] == pytest.approx(-1.125)
    start = track.at(5.0)[0]
    assert ghost.position() == pytest.approx((start[0], start[1]), abs=0.02)  # waiting there
    for _ in range(10):
        clock.advance(0.2)
        dock._on_playback_tick()
    # Same speed, lined up at 5 m: from then on the two dots coincide.
    assert ghost.position() == pytest.approx(dock._dot.position(), abs=0.05)
    dock._on_stop()
    assert not dock._ghost_dots
