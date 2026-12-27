"""Live data that stop arriving are not left on show (ERR-53, reader side).

The overlay kept the last speed, gear, radar cars and standings for ever
when the capture stopped or the game paused, and as every capture writes
the same ``live.json`` it showed the last frame of the previous session
until the car first moved. The reader now calls live only what it has seen
arrive, and drops it 1.5 s after the last change.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtGui import QImage

from lfs_telemetry.app.capture_runner import CaptureRunner
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import _format as fmt
from lfs_telemetry.studio.widgets import live_modules as lm
from lfs_telemetry.studio.widgets.live_data_source import STALE_AFTER_S, LiveDataSource
from lfs_telemetry.studio.widgets.live_modules.session import build_session_view
from lfs_telemetry.studio.widgets.live_tab import _MODULES
from lfs_telemetry.studio.widgets.race_dashboard_dock import RaceDashboardDock
from lfs_telemetry.telemetry.live_publisher import write_snapshot_atomic
from tests.studio._live_fixtures import (
    TYRE_ROWS,
    ManualClock,
    dispose,
    go_stale,
    real_snapshot,
    show,
)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


class _Recorder:
    """Everything a source emits, in order."""

    def __init__(self, source: LiveDataSource) -> None:
        self.snapshots: list[dict] = []
        self.stale: list[bool] = []
        source.snapshot_changed.connect(self.snapshots.append)
        source.stale_changed.connect(self.stale.append)


@pytest.fixture()
def clock():
    return ManualClock()


@pytest.fixture()
def live_file(tmp_path: Path) -> Path:
    return tmp_path / "session" / "live.json"


@pytest.fixture()
def source(qapp, clock, live_file):
    """A source on ``live_file``, ticked by hand with a clock of the test."""
    src = LiveDataSource(clock=clock)
    src.set_path(live_file)
    try:
        yield src
    finally:
        src.stop()


def _publish(path: Path, n: int) -> dict:
    """What the capture does ten times a second: replace the file."""
    snap = real_snapshot(ts=1000.0 + n, samples=n)
    write_snapshot_atomic(path, snap)
    return snap


def _spin(qapp, seconds: float, until=lambda: False) -> None:
    """Run the event loop for *seconds* of real time, or until *until*()."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline and not until():
        qapp.processEvents()
        time.sleep(0.005)


# ---------------------------------------------------------------------------
# The acceptance of the task, in real time
# ---------------------------------------------------------------------------


def test_file_that_stops_updating_goes_stale_within_two_seconds(qapp, live_file):
    source = LiveDataSource(interval_ms=20)
    seen = _Recorder(source)
    source.set_path(live_file)
    source.start()
    try:
        # A capture running: a new snapshot every 50 ms.
        for n in range(8):
            _publish(live_file, n)
            _spin(qapp, 0.05)
        assert source.is_stale is False
        assert seen.stale == [False]
        assert seen.snapshots[-1]["samples"] == 7

        # The capture stops (or the game is paused): the file stays as it is.
        stopped = time.monotonic()
        _spin(qapp, 3.0, until=lambda: source.is_stale)
        elapsed = time.monotonic() - stopped

        assert source.is_stale, "no stale state 3 s after the last snapshot"
        assert STALE_AFTER_S - 0.2 <= elapsed < 2.0
        assert seen.stale == [False, True]
        assert seen.snapshots[-1] == {}
        assert source.snapshot == {}
    finally:
        source.stop()


def test_old_file_is_not_shown_at_start(qapp, live_file):
    """Overlay-only mode: the file of the previous session is still there."""
    left_behind = _publish(live_file, 1)
    old = time.time() - 3600
    os.utime(live_file, (old, old))

    source = LiveDataSource(interval_ms=20)
    seen = _Recorder(source)
    speed = show(lm.SpeedWindow(source))
    source.set_path(live_file)
    source.start()
    try:
        _spin(qapp, 0.4)
        assert seen.snapshots == []
        assert source.is_stale and source.snapshot == {}
        assert speed._value_text() == fmt.NO_VALUE
        assert left_behind["view_speed_kmh"] == 27.3  # the value that must not appear

        # The new capture publishes: now there is something to show.
        _publish(live_file, 2)
        _spin(qapp, 1.0, until=lambda: not source.is_stale)
        assert source.snapshot["samples"] == 2
        assert speed._value_text() == "27"
    finally:
        source.stop()
        dispose(speed)


# ---------------------------------------------------------------------------
# The same rules, tick by tick
# ---------------------------------------------------------------------------


def test_snapshots_are_live_as_they_arrive_and_stale_after_the_timeout(source, clock, live_file):
    seen = _Recorder(source)
    source._tick()  # no file yet
    assert source.is_stale and seen.snapshots == []

    first = _publish(live_file, 1)
    source._tick()
    assert seen.stale == [False]
    assert seen.snapshots == [first]

    # Unchanged file: no new snapshot, still live until the timeout.
    clock.now += STALE_AFTER_S - 0.1
    source._tick()
    assert not source.is_stale and len(seen.snapshots) == 1

    clock.now += 0.2
    source._tick()
    assert seen.stale == [False, True]
    assert seen.snapshots[-1] == {}
    assert source.snapshot == {}

    # Still nothing new: the stale state is announced once, not on every tick.
    clock.now += 10.0
    source._tick()
    assert seen.stale == [False, True] and len(seen.snapshots) == 2

    # The capture resumes.
    second = _publish(live_file, 2)
    source._tick()
    assert seen.stale == [False, True, False]
    assert seen.snapshots[-1] == second


def test_every_new_file_restarts_the_timeout(source, clock, live_file):
    source._tick()  # the reader is looking before the capture starts
    for n in range(40):  # four seconds of a capture at 10 Hz
        _publish(live_file, n)
        clock.now += 0.1
        source._tick()
        assert not source.is_stale
    assert source.snapshot["samples"] == 39


def test_file_already_on_disk_is_only_shown_once_it_changes(source, clock, live_file):
    _publish(live_file, 1)
    seen = _Recorder(source)
    for _ in range(5):
        clock.now += 0.1
        source._tick()
    assert seen.snapshots == [] and source.is_stale

    _publish(live_file, 2)
    source._tick()
    assert [s["samples"] for s in seen.snapshots] == [2]


def test_restarting_the_reader_does_not_bring_old_data_back(source, clock, live_file):
    _publish(live_file, 1)  # already there: not shown
    source._tick()
    _publish(live_file, 2)
    source._tick()
    assert source.snapshot["samples"] == 2

    source.stop()
    assert source.is_stale and source.snapshot == {}
    seen = _Recorder(source)
    source.start()
    source._tick()
    source._tick()
    assert seen.snapshots == [], "the file did not change while the reader was stopped"


def test_same_path_reused_by_a_new_session(source, clock, live_file):
    """Start deletes the ``live.json`` of the capture before and writes it again."""
    _publish(live_file, 1)
    source._tick()
    _publish(live_file, 2)
    source._tick()
    assert not source.is_stale

    live_file.unlink()  # what CaptureRunner.start() does
    seen = _Recorder(source)
    source._tick()
    assert seen.stale == [True] and seen.snapshots == [{}], "a deleted file is dropped at once"

    fresh = _publish(live_file, 3)
    source._tick()
    assert seen.snapshots[-1] == fresh, "the first snapshot of the new session is shown"


def test_one_failed_read_does_not_blank_the_views(source, clock, live_file, monkeypatch):
    """The writer replacing the file must not look like "no file"."""
    _publish(live_file, 1)
    source._tick()
    _publish(live_file, 2)
    source._tick()
    seen = _Recorder(source)

    real_stat = Path.stat

    def locked(self, *args, **kwargs):
        if self == live_file:
            raise PermissionError(13, "sharing violation")
        return real_stat(self, *args, **kwargs)

    monkeypatch.setattr(Path, "stat", locked)
    clock.now += 0.1
    source._tick()
    assert seen.snapshots == [] and seen.stale == []
    assert source.snapshot["samples"] == 2

    # If the file stays unreadable, the data do go stale.
    clock.now += STALE_AFTER_S
    source._tick()
    assert seen.stale == [True]


def test_unreadable_content_is_ignored(source, clock, live_file):
    _publish(live_file, 1)
    source._tick()
    _publish(live_file, 2)
    source._tick()
    seen = _Recorder(source)
    for junk in (b"", b"{not json", b"[1, 2, 3]", b"\xff\xfe"):
        live_file.write_bytes(junk)
        clock.now += 0.05
        source._tick()
    assert seen.snapshots == [] and seen.stale == []
    assert source.snapshot["samples"] == 2


def test_changing_the_file_drops_the_data(source, live_file, tmp_path):
    _publish(live_file, 1)
    source._tick()
    _publish(live_file, 2)
    source._tick()
    seen = _Recorder(source)

    source.set_path(tmp_path / "other" / "live.json")
    assert seen.stale == [True] and seen.snapshots == [{}]


# ---------------------------------------------------------------------------
# Every view has a "no data" state
# ---------------------------------------------------------------------------


def _on_screen(win) -> QImage:
    """The window as it is painted on the screen."""
    img = QImage(win.width(), win.height(), QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    win.render(img)
    return img


def _alpha_of_card(win) -> int:
    img = _on_screen(win)
    return img.pixelColor(img.width() // 2, 3).alpha()


@pytest.mark.parametrize("module_id", [mid for mid, _label, _factory in _MODULES])
def test_every_module_has_a_visible_no_data_state(qapp, clock, module_id):
    """ "No data yet" and "the data stopped" are one picture, and not the live one.

    The whole window used to fade, card included: over a bright sky the
    "NO DATA" caption could not be read. The card now stays as it is; what
    is drawn on it is dimmed, under a label.
    """
    factory = next(f for mid, _label, f in _MODULES if mid == module_id)
    source = LiveDataSource(clock=clock)
    win = show(factory(source, 0.85))
    if hasattr(win, "_clock"):
        win._clock = clock  # the needles, and the lamps that flash
    try:
        assert win.is_stale, "no data before the first snapshot"
        no_data_yet = _on_screen(win)
        card = _alpha_of_card(win)
        assert card > 200, "the card is as solid without data as with them"

        source.feed(real_snapshot())
        assert not win.is_stale
        assert _on_screen(win) != no_data_yet, "live data do not look like no data"
        assert _alpha_of_card(win) == card

        go_stale(source, clock)
        assert win.is_stale
        assert win._snap == {}
        # Stale looks exactly like "no data yet": a window that never had
        # data, at the size this one has now (the session window keeps
        # the height it took for the grid).
        never_fed = show(factory(LiveDataSource(clock=clock), 0.85))
        try:
            never_fed.resize(win.size())
            assert _on_screen(win) == _on_screen(never_fed)
        finally:
            dispose(never_fed)
    finally:
        dispose(win)


def test_no_data_is_not_a_real_zero(qapp, clock):
    """A car standing in the pits at 0 km/h is data: drawn at full strength."""
    source = LiveDataSource(clock=clock)
    win = show(lm.SpeedWindow(source))
    try:
        source.feed(real_snapshot(view_speed_kmh=0.0))
        assert not win.is_stale
        assert win._value_text() == "0"
        standing = _on_screen(win)
        go_stale(source, clock)
        assert win._value_text() == fmt.NO_VALUE
        assert _on_screen(win) != standing
    finally:
        dispose(win)


def test_modules_show_dashes_once_the_data_are_stale(qapp, clock):
    source = LiveDataSource(clock=clock)
    windows = {
        "speed": show(lm.SpeedWindow(source)),
        "gear": show(lm.GearWindow(source)),
        "fuel": show(lm.FuelPctWindow(source)),
        "rpm": show(lm.RpmWindow(source)),
        "gap": show(lm.GapAheadWindow(source)),
        "session": show(lm.SessionInfoWindow(source)),
        "radar": show(lm.RadarWindow(source)),
        "gmeter": show(lm.GMeterWindow(source)),
        "grip": show(lm.TyreRiskWindow(source)),
        "delta": show(lm.DeltaLightsWindow(source)),
        "delta_dial": show(lm.DeltaDialWindow(source)),
    }
    try:
        source.feed(real_snapshot())
        assert windows["speed"]._value_text() == "27"
        assert windows["gear"]._build_view() == "1"
        assert windows["session"]._build_view().position == "P11/11"
        assert windows["delta"]._build_view()[0] == "+2.749"
        assert windows["delta_dial"]._build_view()[0] == "+2.749"

        go_stale(source, clock)

        # The same dashes in every module.
        assert windows["speed"]._value_text() == fmt.NO_VALUE
        assert windows["gear"]._build_view() == fmt.NO_VALUE
        assert windows["fuel"]._value_text() == fmt.NO_VALUE
        assert windows["rpm"]._build_view() == (fmt.NO_VALUE, 0, False, False)
        assert windows["gap"]._build_view() == (tr("AHEAD"), fmt.NO_VALUE, "", False)
        assert windows["session"]._build_view() == build_session_view({})
        assert windows["session"]._build_view().rows == ()
        assert windows["radar"]._build_view() == ((), None, None, (False, False))
        assert windows["gmeter"]._build_view() is None
        assert windows["grip"]._build_view() == ()
        assert windows["delta"]._build_view() == (fmt.NO_VALUE, None, 0.0)
        assert windows["delta_dial"]._build_view() == (fmt.NO_VALUE, None, 0)
    finally:
        dispose(*windows.values())


def test_grip_panel_forgets_its_history_when_the_data_stop(qapp, clock):
    source = LiveDataSource(clock=clock)
    win = show(lm.TyreRiskWindow(source))
    try:
        sliding = [dict(TYRE_ROWS["understeer"], corner=c) for c in ("RL", "RR", "FL", "FR")]
        for _ in range(10):
            source.feed(real_snapshot(tyres=sliding, view_speed_kmh=82.0))
        assert all(w[1] < 60 for w in win._build_view())

        go_stale(source, clock)
        source.feed(real_snapshot())  # the car is back, rolling gently
        # What its tyres say now, at once: nothing of the slide is left.
        assert [w[1] for w in win._build_view()] == [90, 90, 99, 97]
    finally:
        dispose(win)


def test_dashboard_empties_when_the_data_are_stale(qapp, clock):
    source = LiveDataSource(clock=clock)
    dock = show(RaceDashboardDock(CaptureRunner(), SignalBus(), source=source))
    try:
        waiting = tr("No live data. Waiting for the capture…")
        assert dock._context.text() == waiting

        source.feed(real_snapshot())
        assert dock._w_gear._value.text() == "1"
        assert "BL1" in dock._context.text()

        go_stale(source, clock)

        assert dock._context.text() == waiting
        for tile in (dock._w_gear, dock._w_position, dock._w_lap, dock._w_speed, dock._w_fuel_pct):
            assert tile._value.text() == fmt.NO_VALUE
        assert dock._standings_table.text() == tr("No classification data yet.")
        # The average card rotates on a timer: it must not bring a value back.
        dock._rotate_avg_mode()
        assert dock._w_avg._value.text() == "--:--.---"
    finally:
        dock.shutdown()
        dispose(dock)
