"""The Track-map dock draws the per-car KNW AI line from real files.

The dock used to hand the ``.pth`` *file path* to ``compute_profile``,
which needs the parsed path: the resulting ``AttributeError`` was
swallowed and the overlay never rendered. These tests drive the dock
with synthetic ``.pth`` / ``.knw`` files, so they need no LFS install.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pytest

PySide6 = pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from lfs_telemetry.studio.app import create_app  # noqa: E402
from lfs_telemetry.studio.signals import SignalBus  # noqa: E402
from lfs_telemetry.studio.widgets.track_map_dock import LAYER_AI, TrackMapDock  # noqa: E402
from tests.track_builders import build_knw, build_pth, circle_xyz  # noqa: E402

N_NODES = 120
RADIUS = 100.0


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


class _StubLoader:
    def __init__(self) -> None:
        from PySide6.QtCore import QObject, Signal

        class _Bus(QObject):
            lap_loaded = Signal(object, object)
            laps_unloaded = Signal(object)

        self._bus = _Bus()
        self.lap_loaded = self._bus.lap_loaded
        self.laps_unloaded = self._bus.laps_unloaded


@pytest.fixture
def dock(qapp, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A dock whose PTH / KNW search paths point at ``tmp_path`` only."""
    (tmp_path / "XX1.pth").write_bytes(build_pth(circle_xyz(RADIUS, N_NODES), finish_node=30))
    monkeypatch.setattr(
        TrackMapDock,
        "_pth_search_paths",
        staticmethod(lambda track: [tmp_path / f"{track}.pth"]),
    )
    monkeypatch.setattr(
        TrackMapDock,
        "_knw_search_paths",
        staticmethod(lambda track, car: [tmp_path / f"{track}_{car}.knw"]),
    )
    widget = TrackMapDock(_StubLoader(), SignalBus())
    # The AI line is a layer of the map that starts unticked.
    widget.layer_action(LAYER_AI).setChecked(True)
    yield widget
    widget.deleteLater()


def test_knw_line_is_loaded_from_pth_and_knw_files(dock, tmp_path: Path):
    segments = [(0, 0, 40, 0.0, 0.0), (0, 40, 80, 0.0, 0.0), (0, 80, 0, 0.0, 0.0)]
    (tmp_path / "XX1_FBM.knw").write_bytes(build_knw(pth_nodes=N_NODES, segments=segments))
    xy = dock._load_knw_line("xx1", "fbm")
    assert xy is not None, "the KNW overlay did not load"
    assert xy.shape == (N_NODES, 2)
    # Zero lateral offset everywhere: the line is the path itself.
    np.testing.assert_allclose(np.hypot(xy[:, 0], xy[:, 1]), RADIUS, atol=1e-3)
    # The result is cached per (track, car).
    assert dock._load_knw_line("XX1", "FBM") is xy


def test_knw_line_is_drawn_on_the_map(dock, tmp_path: Path):
    segments = [(0, 0, 60, 0.0, 0.0), (0, 60, 0, 0.0, 0.0)]
    (tmp_path / "XX1_XFG.knw").write_bytes(build_knw(pth_nodes=N_NODES, segments=segments))
    dock._render_knw_line("XX1", "XFG")
    assert dock._knw_item is not None


def test_missing_knw_file_gives_no_line(dock):
    assert dock._load_knw_line("XX1", "UF1") is None
    dock._render_knw_line("XX1", "UF1")
    assert dock._knw_item is None


def test_knw_of_another_path_is_reported_not_drawn(dock, tmp_path: Path, caplog):
    """A .knw whose node count differs from the PTH is refused, not stretched."""
    segments = [(0, 0, 100, 0.0, 1.0), (0, 100, 0, 0.0, 0.0)]
    (tmp_path / "XX1_FBM.knw").write_bytes(build_knw(pth_nodes=N_NODES + 80, segments=segments))
    with caplog.at_level("WARNING"):
        assert dock._load_knw_line("XX1", "FBM") is None
    assert any("do not belong together" in r.getMessage() for r in caplog.records)


def test_corrupt_pth_is_reported_not_raised(dock, tmp_path: Path, caplog):
    (tmp_path / "XX1.pth").write_bytes(b"SRPATH" + b"\x00" * 20)
    (tmp_path / "XX1_FBM.knw").write_bytes(build_knw(pth_nodes=N_NODES))
    with caplog.at_level("WARNING"):
        assert dock._load_knw_line("XX1", "FBM") is None
    assert any("not drawn" in r.getMessage() for r in caplog.records)
