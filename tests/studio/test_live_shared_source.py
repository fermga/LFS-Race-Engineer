"""One reader of ``live.json`` for the Live tab and the dashboard (RED-08).

Each of them used to build its own ``LiveDataSource``: the same file was
read and parsed twice, ten times a second, also while the dashboard sat
behind another dock tab and no overlay module was open. Now there is one
reader per capture runner, and it only runs while a view is on screen.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QObject

from lfs_telemetry.app.capture_runner import CaptureRunner
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import _format as fmt
from lfs_telemetry.studio.widgets import live_modules as lm
from lfs_telemetry.studio.widgets.live_data_source import (
    PATH_POLL_S,
    LiveDataSource,
    shared_live_source,
)
from lfs_telemetry.studio.widgets.live_tab import LiveTab
from lfs_telemetry.studio.widgets.race_dashboard_dock import RaceDashboardDock
from lfs_telemetry.telemetry.live_publisher import write_snapshot_atomic
from tests.studio._live_fixtures import ManualClock, dispose, real_snapshot, show


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def clock():
    return ManualClock()


@pytest.fixture()
def window(qapp, tmp_path: Path):
    ws = tmp_path / "captures"
    ws.mkdir()
    win = MainWindow(ws)
    win.show()
    qapp.processEvents()
    try:
        yield win
    finally:
        dispose(win)


def _publish(path: Path, n: int) -> dict:
    snap = real_snapshot(ts=2000.0 + n, samples=n)
    write_snapshot_atomic(path, snap)
    return snap


class _Runner:
    """The part of ``CaptureRunner`` the reader uses."""

    def __init__(self) -> None:
        self.live_file = ""

    def status(self) -> dict:
        return {"running": bool(self.live_file), "live_file": self.live_file}


# ---------------------------------------------------------------------------
# One reader
# ---------------------------------------------------------------------------


def test_live_tab_and_dashboard_share_one_reader(window):
    # The dashboard is not in the window for now; one made for the same
    # capture still reads through the same reader as the Overlay tab.
    live = window._center.live
    dashboard = RaceDashboardDock(window._capture.runner, SignalBus())
    try:
        assert live._source is dashboard._source
        assert live._source is shared_live_source(window._capture.runner)
    finally:
        dashboard.shutdown()
        dispose(dashboard)


def test_each_runner_has_its_own_reader(qapp):
    one, other = CaptureRunner(), CaptureRunner()
    assert shared_live_source(one) is shared_live_source(one)
    assert shared_live_source(one) is not shared_live_source(other)

    tab = LiveTab(one, SignalBus())
    dock = RaceDashboardDock(one, SignalBus())
    try:
        assert tab._source is dock._source is shared_live_source(one)
    finally:
        tab.shutdown()
        dock.shutdown()
        dispose(tab, dock)


def test_file_is_read_once_per_snapshot_however_many_views(qapp, clock, tmp_path):
    live_file = tmp_path / "live.json"
    source = LiveDataSource(clock=clock)
    source.set_path(live_file)
    received: list[dict] = []
    source.snapshot_changed.connect(received.append)
    views = [
        show(lm.GearWindow(source)),
        show(lm.SpeedWindow(source)),
        show(lm.SessionInfoWindow(source)),
        show(RaceDashboardDock(CaptureRunner(), SignalBus(), source=source)),
    ]
    try:
        source._tick()  # looking before the capture publishes
        for n in range(5):
            _publish(live_file, n)
            clock.now += 0.1
            source._tick()
            source._tick()  # a second look at the same file reads nothing
        assert source.reads == 5
        assert [s["samples"] for s in received] == [0, 1, 2, 3, 4]
        assert views[0]._build_view() == "1"
        assert views[3]._w_gear._value.text() == "1"
    finally:
        views[3].shutdown()
        dispose(*views)


def test_views_get_the_same_snapshot_object(qapp):
    """A ``Signal(dict)`` hands every slot a deep copy made by Qt."""
    source = LiveDataSource()
    win = show(lm.SessionInfoWindow(source))
    dock = show(RaceDashboardDock(CaptureRunner(), SignalBus(), source=source))
    seen: list[dict] = []
    source.snapshot_changed.connect(seen.append)
    try:
        snap = real_snapshot()
        source.feed(snap)
        assert seen[0] is snap
        assert win._snap is snap
    finally:
        dock.shutdown()
        dispose(win, dock)


# ---------------------------------------------------------------------------
# Paused while nobody looks
# ---------------------------------------------------------------------------


def test_reader_runs_only_while_a_view_is_on_screen(window, qapp):
    live = window._center.live
    source = live._source
    # Default layout: no overlay module is open.
    assert not source.is_running

    live._checkboxes["gear"].setChecked(True)
    assert source.is_running
    live._checkboxes["speed"].setChecked(True)
    live._checkboxes["gear"].setChecked(False)
    assert source.is_running, "one module is still on screen"
    live._checkboxes["speed"].setChecked(False)
    assert not source.is_running

    # A dashboard on the same capture counts as a view while it is on screen.
    dashboard = RaceDashboardDock(window._capture.runner, SignalBus())
    try:
        dashboard.show()
        qapp.processEvents()
        assert source.is_running, "the dashboard is on screen now"
        dashboard.hide()
        qapp.processEvents()
        assert not source.is_running
    finally:
        dashboard.shutdown()
        dispose(dashboard)


def test_hidden_dashboard_ignores_snapshots_and_catches_up(qapp):
    source = LiveDataSource()
    dock = RaceDashboardDock(CaptureRunner(), SignalBus(), source=source)
    keeper = show(lm.GearWindow(source))  # an overlay module keeps the data live
    try:
        source.feed(real_snapshot())
        assert dock._w_gear._value.text() == fmt.NO_VALUE, "not on screen: labels untouched"
        assert not dock._avg_timer.isActive()

        dock.show()
        assert dock._w_gear._value.text() == "1"
        assert dock._avg_timer.isActive()

        dock.hide()
        source.feed(real_snapshot(view_gear=4))
        assert dock._w_gear._value.text() == "1"
        assert not dock._avg_timer.isActive()

        keeper.hide()
        assert not source.has_viewers
    finally:
        dock.shutdown()
        dispose(dock, keeper)


def test_hidden_module_ignores_snapshots_and_catches_up(qapp):
    source = LiveDataSource()
    win = lm.SpeedWindow(source)
    keeper = show(lm.GearWindow(source))  # keeps the data live meanwhile
    try:
        source.feed(real_snapshot())
        assert win._snap == {}, "a hidden module does not follow the source"

        win.show()
        assert win._value_text() == "27"

        win.hide()
        source.feed(real_snapshot(view_speed_kmh=140.0))
        assert win._value_text() == "27"
        win.show()
        assert win._value_text() == "140"
    finally:
        dispose(win, keeper)


def test_pausing_drops_the_data(qapp, clock):
    """What was on show when the last view left is not shown to the next one."""
    source = LiveDataSource(clock=clock)
    first = show(lm.SpeedWindow(source))
    source.feed(real_snapshot())
    assert not source.is_stale
    first.hide()
    assert not source.is_running
    assert source.is_stale and source.snapshot == {}

    second = show(lm.SpeedWindow(source))
    try:
        assert source.is_running
        assert second._value_text() == fmt.NO_VALUE
    finally:
        dispose(first, second)


def test_viewer_deleted_without_being_hidden_stops_the_reader(qapp):
    source = LiveDataSource()
    viewer = QObject()
    source.add_viewer(viewer)
    assert source.is_running
    viewer.deleteLater()
    del viewer
    qapp.sendPostedEvents(None, 52)  # QEvent.DeferredDelete
    qapp.processEvents()
    assert not source.is_running


def test_start_and_stop_still_work_without_views(qapp):
    source = LiveDataSource()
    source.start()
    assert source.is_running
    source.start()
    source.stop()
    assert not source.is_running
    source.shutdown()
    source.shutdown()
    assert not source.is_running


# ---------------------------------------------------------------------------
# The runner names the file
# ---------------------------------------------------------------------------


def test_reader_follows_the_runners_live_file(qapp, tmp_path):
    runner = _Runner()
    source = shared_live_source(runner)
    clock = ManualClock()
    source._clock = clock
    first, second = tmp_path / "a" / "live.json", tmp_path / "b" / "live.json"
    win = show(lm.SpeedWindow(source))
    try:
        source._tick()
        assert source._path is None

        runner.live_file = str(first)  # the user starts a capture
        clock.now += PATH_POLL_S
        source._tick()
        assert source._path == first
        _publish(first, 1)
        source._tick()
        assert win._value_text() == "27"

        runner.live_file = str(second)  # a new session, another folder
        _publish(second, 2)  # written before the reader notices
        clock.now += PATH_POLL_S
        source._tick()
        assert source._path == second
        assert win._value_text() == fmt.NO_VALUE, "the old session is no longer shown"
        _publish(second, 3)
        source._tick()
        assert source.snapshot["samples"] == 3
    finally:
        dispose(win)
