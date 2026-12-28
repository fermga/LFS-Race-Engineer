"""The map and elevation docks redraw only what changed (OPT-15).

Every redraw used to rebuild every item of both docks, copy a 26 MB
picture and, with a mesh, search it again. These tests count what is
built, read and decoded while the cursor moves, while the same lap comes
back, and while the selection moves between laps of one track.
"""

from __future__ import annotations

import math
import os
import sys
import threading
from collections import Counter
from pathlib import Path

import numpy as np
import pyqtgraph as pg
import pytest

PySide6 = pytest.importorskip("PySide6")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QRectF  # noqa: E402
from PySide6.QtGui import QImage, QPixmap  # noqa: E402

from lfs_telemetry.studio.app import create_app  # noqa: E402
from lfs_telemetry.studio.signals import SignalBus  # noqa: E402
from lfs_telemetry.studio.widgets import track_elevation_dock as elevation_module  # noqa: E402
from lfs_telemetry.studio.widgets import track_map_dock as map_module  # noqa: E402
from lfs_telemetry.studio.widgets._background import BackgroundJobs  # noqa: E402
from lfs_telemetry.studio.widgets.track_elevation_dock import TrackElevationDock  # noqa: E402
from lfs_telemetry.studio.widgets.track_map_dock import (  # noqa: E402
    LAYER_PICTURE,
    LAYER_REFERENCE,
    TrackMapDock,
)
from lfs_telemetry.telemetry.track.loader import load_track_geometry  # noqa: E402
from lfs_telemetry.telemetry.track.overlay import OverlayCalibration  # noqa: E402
from tests.studio._dock_fixtures import (  # noqa: E402
    StubLoader,
    deliver,
    make_lap,
    make_track,
    make_track_folders,
    write_mesh,
)
from tests.studio._workbook_fixtures import dispose  # noqa: E402

RADIUS = 100.0
LAP = 2.0 * math.pi * RADIUS


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def built(monkeypatch: pytest.MonkeyPatch) -> Counter:
    """Counts every plot item, pixmap and curve update made from now on."""
    counts: Counter = Counter()

    def counting(cls, method: str, label: str) -> None:
        original = getattr(cls, method)

        def wrapper(*args, **kwargs):
            counts[label] += 1
            return original(*args, **kwargs)

        monkeypatch.setattr(cls, method, wrapper)

    for cls in (pg.PlotDataItem, pg.ScatterPlotItem, pg.ImageItem, pg.FillBetweenItem):
        counting(cls, "__init__", f"new {cls.__name__}")
    counting(pg.PlotDataItem, "setData", "PlotDataItem.setData")
    counting(pg.ScatterPlotItem, "setData", "ScatterPlotItem.setData")
    counting(pg.ImageItem, "setImage", "ImageItem.setImage")
    counting(QPixmap, "fromImage", "QPixmap.fromImage")
    return counts


def _pictures_in(folder: Path, monkeypatch, *envs: str) -> None:
    """Small pictures of ``envs`` in ``folder``, the only place the map dock looks."""
    folder.mkdir(parents=True, exist_ok=True)
    for env in envs:
        image = QImage(64, 64, QImage.Format.Format_RGB32)
        image.fill(0x405060)
        assert image.save(str(folder / f"{env}.png"))

    def find(env: str):
        path = folder / f"{env.upper()}.png"
        return path if path.exists() else None

    monkeypatch.setattr(map_module, "find_overlay_image", find)


# ---------------------------------------------------------------------------
# Map dock
# ---------------------------------------------------------------------------


@pytest.fixture
def map_scene(qapp, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Ring track "BL1" with its table and PTH in the isolated profile."""

    profile = make_track_folders()
    track = make_track(profile / "smx", "BL1", radius=RADIUS, n_nodes=120, finish_node=30)
    road = load_track_geometry("BL1", path=track.table_path)
    monkeypatch.setattr(map_module, "cached_track_geometry", lambda name: road)
    _pictures_in(tmp_path / "pictures", monkeypatch, "BL", "AS", "KY")
    bus, loader = SignalBus(), StubLoader()
    dock = TrackMapDock(loader, bus)
    dock.layer_action(LAYER_REFERENCE).setChecked(True)
    dock.resize(600, 600)
    dock.show()
    yield track, dock, bus, loader
    dispose(dock)


def test_map_cursor_moves_rebuild_nothing(map_scene, built, qapp):
    track, dock, bus, loader = map_scene
    lap = make_lap(track)
    deliver(bus, loader, [lap])
    assert dock.wait_until_idle()
    assert dock._overlay_item is not None
    assert dock._rline_item is not None and dock._outline.isVisible()
    assert any(label.isVisible() for label in dock._corner_labels)
    qapp.processEvents()
    stats_before = dict(dock.stats)
    built.clear()
    for position in np.linspace(0.0, LAP, 300):
        bus.cursor_moved.emit(float(position))
    qapp.processEvents()
    assert dict(built) == {}, f"moving the cursor rebuilt something: {dict(built)}"
    assert dict(dock.stats) == stats_before
    # ... and the dot did move.
    here = track.at(LAP)[0]
    assert dock._dot.position() == pytest.approx((here[0], here[1]), abs=0.5)


def test_map_same_lap_delivered_again_rebuilds_nothing(map_scene, built):
    """Every tab asks the loader for the lap; each answer used to redraw the map."""
    track, dock, bus, loader = map_scene
    lap = make_lap(track)
    deliver(bus, loader, [lap])
    assert dock.wait_until_idle()
    stats_before = dict(dock.stats)
    built.clear()
    for _ in range(5):
        loader.lap_loaded.emit(lap.source_path, lap)
    assert dict(built) == {}
    assert dict(dock.stats) == stats_before


def test_map_changing_lap_keeps_the_picture_and_the_track_layers(map_scene, built):
    track, dock, bus, loader = map_scene
    first, second = make_lap(track, "a.csv"), make_lap(track, "b.csv", start_m=5.0)
    deliver(bus, loader, [first])
    assert dock.wait_until_idle()
    assert dock.stats["picture_decodes"] == 1 and dock.stats["picture"] == 1
    assert dock.stats["reference_line"] == 1
    assert dock.stats["outline"] == 1
    picture_before = dock._picture_item.pixmap().cacheKey()
    built.clear()
    deliver(bus, loader, [second])
    deliver(bus, loader, [first, second])
    deliver(bus, loader, [second])
    assert dock.wait_until_idle()
    assert dock.stats["picture_decodes"] == 1, "the picture was decoded again"
    assert dock.stats["picture"] == 1 and dock.stats["reference_line"] == 1
    assert dock.stats["outline"] == 1
    assert dock._picture_item.pixmap().cacheKey() == picture_before
    assert built["QPixmap.fromImage"] == 0 and built["new ImageItem"] == 0
    # One more polyline item for the two-lap selection, and nothing else new.
    assert built["new PlotDataItem"] == 1
    assert set(dock._lines) == {second.source_path}
    # The two-lap selection was painted (the second lap against the first), once.
    assert dock.stats["paint"] == 1


def test_map_keeps_the_pictures_of_two_environments_only(map_scene):
    track, dock, bus, loader = map_scene
    for name in ("BL1", "AS3", "KY2"):
        deliver(bus, loader, [make_lap(track, f"{name}.csv", track_name=name)])
        assert dock.wait_until_idle()
        assert dock._overlay_item is not None
    assert len(dock._pixmaps) == TrackMapDock.PICTURE_CACHE_SIZE == 2
    assert dock.picture_cache_bytes() == 2 * 64 * 64 * 4
    assert dock.stats["picture_decodes"] == 3
    # The one before is still there; the oldest has to be decoded again.
    deliver(bus, loader, [make_lap(track, "AS3.csv", track_name="AS3")])
    assert dock.wait_until_idle()
    assert dock.stats["picture_decodes"] == 3
    deliver(bus, loader, [make_lap(track, "BL1.csv", track_name="BL1")])
    assert dock.wait_until_idle()
    assert dock.stats["picture_decodes"] == 4
    assert len(dock._pixmaps) == 2


def test_real_picture_cache_stays_within_two_environments(qapp, tmp_path, monkeypatch):
    """With the bundled 2560 x 2560 pictures: 26 MB each, 52 MB at most."""
    track = make_track(tmp_path, "XX1", radius=RADIUS, n_nodes=120, finish_node=30)
    bus, loader = SignalBus(), StubLoader()
    dock = TrackMapDock(loader, bus)
    try:
        for name in ("BL1", "FE2", "SO4", "WE1"):
            deliver(bus, loader, [make_lap(track, f"{name}.csv", track_name=name)])
            assert dock.wait_until_idle()
            assert dock._overlay_item is not None, f"no picture for {name}"
            assert dock.picture_cache_bytes() <= 2 * 2560 * 2560 * 4
        assert dock.picture_cache_bytes() == 2 * 2560 * 2560 * 4
    finally:
        dispose(dock)


def test_map_calibration_moves_the_picture_without_decoding_it(map_scene, built):
    track, dock, bus, loader = map_scene
    deliver(bus, loader, [make_lap(track)])
    assert dock.wait_until_idle()
    assert dock._picture_item.world_rect() == QRectF(-32.0, -32.0, 64.0, 64.0)
    built.clear()
    dock._apply_calibration_preview("BL", OverlayCalibration(scale=2.0, dx_m=10.0, dy_m=-5.0))
    assert dock._picture_item.world_rect() == QRectF(-54.0, -69.0, 128.0, 128.0)
    assert dict(built) == {}
    assert dock.stats["picture_decodes"] == 1
    # Opacity and visibility touch nothing either.
    dock._on_overlay_opacity(80)
    dock.layer_action(LAYER_PICTURE).setChecked(False)
    assert dock._overlay_item is None
    dock.layer_action(LAYER_PICTURE).setChecked(True)
    assert dock._overlay_item is not None
    assert dict(built) == {} and dock.stats["picture_decodes"] == 1


def test_picture_is_the_right_way_up(map_scene, tmp_path, monkeypatch, qapp):
    """Row 0 of the picture is its northern edge: red on top must be drawn at +Y."""
    track, dock, bus, loader = map_scene
    folder = tmp_path / "updown"
    folder.mkdir()
    image = QImage(64, 64, QImage.Format.Format_RGB32)
    image.fill(0x0000FF)  # blue ...
    for x in range(64):
        for y in range(32):
            image.setPixel(x, y, 0xFFFF0000)  # ... with a red northern half
    assert image.save(str(folder / "BL.png"))
    monkeypatch.setattr(map_module, "find_overlay_image", lambda env: folder / "BL.png")
    dock._picture_paths.clear()
    deliver(bus, loader, [make_lap(track)])
    assert dock.wait_until_idle()
    item = dock._picture_item
    # Pixel (x, y) of the picture -> plot coordinates.
    north = item.mapToParent(32.0, 4.0)
    south = item.mapToParent(32.0, 60.0)
    assert north.y() == pytest.approx(28.0) and south.y() == pytest.approx(-28.0)
    assert north.x() == pytest.approx(0.0)


def test_map_zoom_survives_another_lap_of_the_same_track(map_scene):
    track, dock, bus, loader = map_scene
    deliver(bus, loader, [make_lap(track, "a.csv")])
    view_box = dock._plot.getViewBox()
    fits = dock.stats["view_fits"]
    assert fits == 1
    view_box.setRange(xRange=(10.0, 30.0), yRange=(40.0, 60.0), padding=0)  # the user zooms in

    def looking_at() -> tuple[float, float, float]:
        (x0, x1), (y0, y1) = view_box.viewRange()
        return (x0 + x1) / 2.0, y0, y1

    zoomed = looking_at()
    assert zoomed == pytest.approx((20.0, 40.0, 60.0))
    deliver(bus, loader, [make_lap(track, "b.csv", start_m=3.0)])
    deliver(bus, loader, [make_lap(track, "a.csv"), make_lap(track, "c.csv")])
    assert looking_at() == pytest.approx(zoomed)
    assert dock.stats["view_fits"] == fits
    # Another track is another map: fitted again.
    deliver(bus, loader, [make_lap(track, "other.csv", track_name="AS1")])
    assert dock.stats["view_fits"] == fits + 1
    assert looking_at() != pytest.approx(zoomed)


# ---------------------------------------------------------------------------
# Elevation dock
# ---------------------------------------------------------------------------


@pytest.fixture
def elevation_scene(qapp, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Ring track known as BL1 and BL2, with a Blackwood mesh around it."""
    elevation_module.forget_meshes()
    track = make_track(tmp_path / "t", "BL1", radius=RADIUS, n_nodes=120, finish_node=30)
    monkeypatch.setattr(
        elevation_module,
        "cached_track_geometry",
        lambda name: load_track_geometry(name, path=track.table_path),
    )
    folder = tmp_path / "smx"
    write_mesh(folder, track, stem="Blackwood_3DH")
    monkeypatch.setattr(elevation_module, "smx_search_dirs", lambda: [folder])
    bus, loader = SignalBus(), StubLoader()
    dock = TrackElevationDock(loader, bus)
    dock.resize(800, 400)
    dock.show()
    yield track, dock, bus, loader
    dispose(dock)
    elevation_module.forget_meshes()


def test_elevation_cursor_moves_rebuild_nothing(elevation_scene, built, qapp):
    track, dock, bus, loader = elevation_scene
    deliver(bus, loader, [make_lap(track)])
    assert dock.wait_until_idle()
    assert dock._envelope_item is not None and dock._strip_item is not None
    qapp.processEvents()
    stats_before = dict(dock.stats)
    reads_before = elevation_module.mesh_reads
    built.clear()
    for position in np.linspace(0.0, LAP, 300):
        bus.cursor_moved.emit(float(position))
    qapp.processEvents()
    assert dict(built) == {}, f"moving the cursor rebuilt something: {dict(built)}"
    assert dict(dock.stats) == stats_before
    assert elevation_module.mesh_reads == reads_before
    assert dock._dot.position()[0] == pytest.approx(LAP, abs=2.1)


def test_elevation_same_lap_delivered_again_rebuilds_nothing(elevation_scene, built):
    track, dock, bus, loader = elevation_scene
    lap = make_lap(track)
    deliver(bus, loader, [lap])
    assert dock.wait_until_idle()
    stats_before = dict(dock.stats)
    built.clear()
    for _ in range(5):
        loader.lap_loaded.emit(lap.source_path, lap)
    assert dock.wait_until_idle()
    assert dict(built) == {}
    assert dict(dock.stats) == stats_before


def test_elevation_changing_lap_does_not_read_the_mesh_again(elevation_scene, built):
    track, dock, bus, loader = elevation_scene
    first, second = make_lap(track, "a.csv"), make_lap(track, "b.csv")
    reads = elevation_module.mesh_reads
    deliver(bus, loader, [first])
    assert dock.wait_until_idle()
    assert elevation_module.mesh_reads == reads + 1
    assert dock.stats["terrain_jobs"] == 1 and dock.stats["side_views"] == 1
    built.clear()
    deliver(bus, loader, [second])
    deliver(bus, loader, [first, second])
    deliver(bus, loader, [first])
    assert dock.wait_until_idle()
    assert elevation_module.mesh_reads == reads + 1, "the mesh was parsed again"
    assert dock.stats["terrain_jobs"] == 1 and dock.stats["side_views"] == 1
    assert built["new PlotDataItem"] <= 1  # the second curve of the two-lap selection
    assert built["new ImageItem"] == 0 and built["new FillBetweenItem"] == 0
    # Laps of the same length over the same track: the track items stay as they are.
    assert built["ImageItem.setImage"] == 0


def test_laps_that_come_while_the_mesh_is_read_do_not_ask_for_it_again(
    elevation_scene, monkeypatch
):
    """Each of them added an answer: the terrain was put away and drawn once per lap."""
    track, dock, bus, loader = elevation_scene
    release = threading.Event()
    real_build = elevation_module.build_track_side_view

    def slow_build(name, lookup=None):
        release.wait(10.0)
        return real_build(name, lookup)

    monkeypatch.setattr(elevation_module, "build_track_side_view", slow_build)
    lap = make_lap(track)
    deliver(bus, loader, [lap])
    for _ in range(4):
        loader.lap_loaded.emit(lap.source_path, lap)
    release.set()
    assert dock.wait_until_idle()
    assert dock.stats["terrain_jobs"] == 1 and dock.stats["side_views"] == 1
    assert dock._envelope_item is not None


def test_configurations_of_one_environment_share_the_mesh(elevation_scene):
    """BL1, BL2, BL1R ... used to keep a copy of the Blackwood mesh each."""
    track, dock, bus, loader = elevation_scene
    reads = elevation_module.mesh_reads
    for name in ("BL1", "BL2", "BL1R", "BL1"):
        deliver(bus, loader, [make_lap(track, f"{name}.csv", track_name=name)])
        assert dock.wait_until_idle()
        assert dock._envelope_item is not None
    assert elevation_module.mesh_reads == reads + 1
    assert dock.stats["side_views"] == 3  # one per track, none twice


def test_elevation_window_stays_responsive_while_the_mesh_is_read(elevation_scene, monkeypatch):
    """The mesh is read on a worker thread; until it arrives only the lap is drawn."""
    track, dock, bus, loader = elevation_scene
    gui_thread = threading.get_ident()
    seen: list[int] = []
    release = threading.Event()
    real_build = elevation_module.build_track_side_view

    def slow_build(name, lookup=None):
        seen.append(threading.get_ident())
        release.wait(10.0)
        return real_build(name, lookup)

    monkeypatch.setattr(elevation_module, "build_track_side_view", slow_build)
    lap = make_lap(track)
    deliver(bus, loader, [lap])  # returns at once
    assert dock._profile_item is not None, "the height the lap drove at, meanwhile"
    assert dock._envelope_item is None
    release.set()
    assert dock.wait_until_idle()
    assert seen and seen[0] != gui_thread
    assert dock._envelope_item is not None


# ---------------------------------------------------------------------------
# BackgroundJobs
# ---------------------------------------------------------------------------


def test_background_job_runs_elsewhere_and_reports_here(qapp):
    jobs = BackgroundJobs()
    gui_thread = threading.get_ident()
    got: list[tuple] = []
    started = jobs.submit(
        "a", threading.get_ident, lambda r, e: got.append((r, e, threading.get_ident()))
    )
    assert started and jobs.is_running("a") and jobs.pending == 1
    assert jobs.wait(5000)
    assert len(got) == 1
    worker, error, delivered_on = got[0]
    assert error is None and worker != gui_thread and delivered_on == gui_thread
    assert not jobs.is_running("a") and jobs.pending == 0
    jobs.shutdown()


def test_background_job_failure_reaches_the_callback(qapp):
    jobs = BackgroundJobs()
    got: list[tuple] = []

    def fail():
        raise ValueError("no such mesh")

    jobs.submit("bad", fail, lambda r, e: got.append((r, e)))
    assert jobs.wait(5000)
    assert got[0][0] is None and isinstance(got[0][1], ValueError)
    jobs.shutdown()


def test_background_job_with_the_same_key_is_not_started_twice(qapp):
    jobs = BackgroundJobs()
    gate = threading.Event()
    runs: list[int] = []
    got: list[str] = []

    def work():
        gate.wait(10.0)
        runs.append(1)
        return "done"

    assert jobs.submit("k", work, lambda r, e: got.append(f"first {r}")) is True
    assert jobs.submit("k", work, lambda r, e: got.append(f"second {r}")) is False
    gate.set()
    assert jobs.wait(5000)
    assert runs == [1] and got == ["first done", "second done"]
    jobs.shutdown()


def test_background_jobs_deliver_nothing_after_shutdown(qapp):
    jobs = BackgroundJobs()
    gate = threading.Event()
    got: list[object] = []
    jobs.submit("slow", lambda: gate.wait(10.0), lambda r, e: got.append(r))
    jobs.submit("queued", lambda: 1, lambda r, e: got.append(r))
    gate.set()
    jobs.shutdown()
    jobs.shutdown()  # twice is fine
    qapp.processEvents()
    assert got == []
    assert jobs.submit("late", lambda: 1, lambda r, e: got.append(r)) is False
    assert jobs.pending == 0
