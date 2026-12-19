"""Shared pieces of the map and elevation dock tests.

The synthetic track, lap and mesh come from :mod:`tests.track_scenes`;
here are the Qt-side stand-ins. Nothing reads a capture or an LFS install.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QCoreApplication, QObject, Signal

from lfs_telemetry.telemetry.lap import LapTelemetry
from tests.track_scenes import (  # noqa: F401  (re-exported for the dock tests)
    GREEN,
    GREY,
    SyntheticTrack,
    make_lap,
    make_track,
    make_track_from,
    ring_mesh_bytes,
    write_knw,
    write_mesh,
)


class StubLoader(QObject):
    """Stands in for ``LapLoader``: a test delivers laps by emitting itself."""

    lap_loaded = Signal(object, object)
    lap_failed = Signal(object, str)


def make_fake_lfs(folder: Path) -> Path:
    """An empty folder that passes for an LFS install (it has a ``cfg.txt``)."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "cfg.txt").write_text("OutSim Mode 0\n", encoding="latin-1")
    (folder / "data" / "smx").mkdir(parents=True, exist_ok=True)
    (folder / "data" / "knw").mkdir(parents=True, exist_ok=True)
    return folder


def no_lfs_on_this_machine(monkeypatch) -> None:
    """Make the auto-detection find nothing, whatever is installed here."""
    from lfs_telemetry import lfs_paths

    monkeypatch.setattr(lfs_paths, "_STATIC_CANDIDATES", ())
    monkeypatch.setattr(lfs_paths, "_registry_lfs_dir", lambda: None)
    lfs_paths._static_autodetect_candidates.cache_clear()


def deliver(bus, loader: StubLoader, laps: list[LapTelemetry]) -> None:
    """Select ``laps`` on the bus and hand them over as the loader would."""
    bus.laps_selected.emit([lap.source_path for lap in laps])
    for lap in laps:
        loader.lap_loaded.emit(lap.source_path, lap)
    QCoreApplication.processEvents()
