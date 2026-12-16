"""Closing the window stops what the map and elevation docks run (ERR-52).

A widget inside the main window never receives a close event: only the
window being closed does. The docks' ``closeEvent`` therefore never ran
in the application, and the replay timer kept ticking until the process
ended. They now have a public ``shutdown()`` that the window calls.
"""

from __future__ import annotations

import math
import os
import sys
import threading
from pathlib import Path

import pytest

PySide6 = pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QMessageBox  # noqa: E402

from lfs_telemetry.studio.app import create_app  # noqa: E402
from lfs_telemetry.studio.main_window import MainWindow  # noqa: E402
from lfs_telemetry.studio.signals import SignalBus  # noqa: E402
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
    write_mesh,
)
from tests.studio._workbook_fixtures import dispose  # noqa: E402

RADIUS = 100.0
LAP = 2.0 * math.pi * RADIUS


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def track(tmp_path: Path, monkeypatch):
    no_lfs_on_this_machine(monkeypatch)
    return make_track(tmp_path / "t", "XX1", radius=RADIUS, n_nodes=120, finish_node=30)


def test_closing_the_window_stops_the_replay_and_the_background_work(
    qapp, tmp_path, monkeypatch, track
):
    workspace = tmp_path / "captures"
    workspace.mkdir()
    win = MainWindow(workspace)
    win.show()
    child_close_events: list[str] = []
    monkeypatch.setattr(
        TrackMapDock, "closeEvent", lambda self, event: child_close_events.append("map")
    )
    monkeypatch.setattr(
        TrackElevationDock, "closeEvent", lambda self, event: child_close_events.append("elev")
    )
    try:
        lap = make_lap(track)
        win._signals.laps_selected.emit([lap.source_path])
        win._loader.lap_loaded.emit(lap.source_path, lap)
        map_dock, elevation_dock = win._track_map, win._track_elev
        map_dock._on_play_pause()
        assert map_dock._playback_timer.isActive()
        assert not map_dock._jobs.closed and not elevation_dock._jobs.closed
    finally:
        monkeypatch.setattr(
            QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Discard
        )
        assert win.close() is True
    assert not map_dock._playback_timer.isActive(), "the replay timer outlived the window"
    assert map_dock._jobs.closed and elevation_dock._jobs.closed
    assert map_dock._jobs.pending == 0 and elevation_dock._jobs.pending == 0
    # It is the window that did it: the docks themselves were never told.
    assert child_close_events == []


def test_a_refused_close_shuts_nothing_down(qapp, tmp_path, monkeypatch):
    """Cancel on "unsaved changes": the window stays, and so does everything in it."""
    workspace = tmp_path / "captures"
    workspace.mkdir()
    win = MainWindow(workspace)
    win.show()
    try:
        win._charts._dirty = True
        monkeypatch.setattr(
            QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Cancel
        )
        assert win.close() is False
        assert not win._track_map._jobs.closed and not win._track_elev._jobs.closed
    finally:
        monkeypatch.setattr(
            QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Discard
        )
        win.close()


def test_map_shutdown_is_final_and_can_be_repeated(qapp, track):
    bus, loader = SignalBus(), StubLoader()
    dock = TrackMapDock(loader, bus)
    try:
        first, second = make_lap(track, "a.csv"), make_lap(track, "b.csv", start_m=4.0)
        deliver(bus, loader, [first, second])
        dock._on_play_pause()
        assert dock._is_playing() and dock._ghost_dots
        dock.shutdown()
        dock.shutdown()
        assert not dock._is_playing() and not dock._ghost_dots
        assert dock._jobs.closed
        # Nothing starts again, and late signals do no harm.
        dock._on_play_pause()
        assert not dock._is_playing()
        decodes = dock.stats["picture_decodes"]
        deliver(bus, loader, [make_lap(track, "late.csv", track_name="BL1")])
        bus.cursor_moved.emit(50.0)
        assert dock.stats["picture_decodes"] == decodes
        assert dock._jobs.pending == 0
    finally:
        dispose(dock)


def test_elevation_shutdown_drops_a_mesh_still_being_read(qapp, tmp_path, monkeypatch, track):
    elevation_module.forget_meshes()
    monkeypatch.setattr(
        elevation_module,
        "cached_track_geometry",
        lambda name: load_track_geometry(name, path=track.table_path),
    )
    folder = tmp_path / "smx"
    write_mesh(folder, track)
    monkeypatch.setattr(elevation_module, "smx_search_dirs", lambda: [folder])
    release = threading.Event()
    real_build = elevation_module.build_track_side_view

    def slow_build(name, lookup=None):
        release.wait(10.0)
        return real_build(name, lookup)

    monkeypatch.setattr(elevation_module, "build_track_side_view", slow_build)
    bus, loader = SignalBus(), StubLoader()
    dock = TrackElevationDock(loader, bus)
    try:
        lap = make_lap(track)
        deliver(bus, loader, [lap])
        assert dock._jobs.pending == 1
        release.set()
        dock.shutdown()
        dock.shutdown()
        qapp.processEvents()
        assert dock._jobs.closed and dock._jobs.pending == 0
        assert dock._envelope_item is None, "a result arrived after shutdown"
        # Late signals do no harm and start nothing.
        deliver(bus, loader, [lap])
        assert dock._jobs.pending == 0
        assert "…" not in dock.status_text()
    finally:
        dispose(dock)
        elevation_module.forget_meshes()
