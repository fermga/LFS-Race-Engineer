"""Old AI-line preferences and files must not bring that layer back to the map."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from lfs_telemetry.lfs_paths import settings
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets.track_map_dock import LAYER_EDGES, TrackMapDock
from tests.studio._dock_fixtures import (
    StubLoader,
    deliver,
    make_lap,
    make_track,
    make_track_folders,
    write_knw,
)
from tests.studio._workbook_fixtures import dispose


@pytest.mark.parametrize("old_preference", [True, False])
def test_old_ai_setting_never_checks_or_loads_knw_files(monkeypatch, old_preference):
    app = create_app([sys.argv[0]])
    profile = make_track_folders()
    track = make_track(profile / "smx", "XX1", radius=100.0, n_nodes=120, finish_node=30)
    knw = write_knw(track, "XFG")
    knw.replace(profile / "knw" / knw.name)
    settings().setValue("track_map/layer_ai", old_preference)
    accesses = []

    def watch(method):
        def checked(path, *args, **kwargs):
            if path.suffix.lower() == ".knw":
                accesses.append(path)
            return method(path, *args, **kwargs)

        return checked

    monkeypatch.setattr(Path, "stat", watch(Path.stat))
    monkeypatch.setattr(Path, "open", watch(Path.open))
    bus, loader = SignalBus(), StubLoader()
    dock = TrackMapDock(loader, bus)
    try:
        # A matching file for one car, none for the second.
        for car in ("XFG", "FBM"):
            deliver(bus, loader, [make_lap(track, f"{car}.csv", car=car)])
            app.processEvents()
            assert dock._outline.isVisible() and dock.layer_action(LAYER_EDGES).isEnabled()
        assert "ai" not in dock._layer_actions
        assert "ai_line" not in dock.stats
        assert not accesses
    finally:
        dispose(dock)
