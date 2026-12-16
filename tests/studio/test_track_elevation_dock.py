"""The elevation dock on a synthetic track, lap and mesh (ERR-29).

The track is a ring written as PTH bytes, the mesh a banked road around
it; no LFS install and no capture is read. The last test runs the dock on
the real lap and the official Blackwood mesh when both are on the machine.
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

from PySide6.QtCore import QPointF  # noqa: E402

from lfs_telemetry import lfs_paths  # noqa: E402
from lfs_telemetry.studio.app import create_app  # noqa: E402
from lfs_telemetry.studio.i18n import tr  # noqa: E402
from lfs_telemetry.studio.signals import SignalBus  # noqa: E402
from lfs_telemetry.studio.widgets import track_elevation_dock as dock_module  # noqa: E402
from lfs_telemetry.studio.widgets.track_elevation_dock import (  # noqa: E402
    BLIND_CREST_SIGHT_M,
    MeshLookup,
    TrackElevationDock,
    build_track_side_view,
    find_mesh_for_track,
    smx_search_dirs,
    surface_strip_rgba,
)
from lfs_telemetry.telemetry.track import geom3d  # noqa: E402
from lfs_telemetry.telemetry.track.loader import load_track_geometry  # noqa: E402
from tests.studio._dock_fixtures import (  # noqa: E402
    GREEN,
    GREY,
    StubLoader,
    deliver,
    make_fake_lfs,
    make_lap,
    make_track,
    no_lfs_on_this_machine,
    write_mesh,
)
from tests.studio._workbook_fixtures import dispose  # noqa: E402
from tests.synth import real_lap_csv  # noqa: E402

RADIUS = 150.0
LAP = 2.0 * math.pi * RADIUS


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def _hill(angle: np.ndarray) -> np.ndarray:
    """A gentle hill: 6 m up and down once round the lap."""
    return 6.0 * np.sin(angle)


@pytest.fixture
def scene(qapp, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A ring track the dock knows the geometry of, with no LFS on the machine."""
    no_lfs_on_this_machine(monkeypatch)
    track = make_track(
        tmp_path / "tracks", "XX1", radius=RADIUS, n_nodes=180, finish_node=40, height=_hill
    )
    tables = {track.name: track.table_path}

    def geometry_of(name: str):
        path = tables.get(name)
        return load_track_geometry(name, path=path) if path is not None else None

    monkeypatch.setattr(dock_module, "cached_track_geometry", geometry_of)
    bus = SignalBus()
    loader = StubLoader()
    dock = TrackElevationDock(loader, bus)
    dock.resize(900, 420)
    dock.show()
    yield track, dock, bus, loader, tables
    dispose(dock)


def _use_meshes_in(monkeypatch, folder: Path) -> None:
    monkeypatch.setattr(dock_module, "smx_search_dirs", lambda: [folder])


# ---------------------------------------------------------------------------
# Laps on the lap ruler
# ---------------------------------------------------------------------------


def test_lap_is_drawn_against_its_lap_position(scene):
    track, dock, bus, loader, _ = scene
    lap = make_lap(track, "flying.csv", start_m=7.0)
    deliver(bus, loader, [lap])
    line = dock._lines[lap.source_path]
    x, z = line.getData()
    assert x[0] == pytest.approx(7.0)
    assert x[-1] == pytest.approx(7.0 + LAP, abs=2.1)
    # Height of the path under the car (the lap fixture rides 0.4 m below it).
    np.testing.assert_allclose(z, track.at(x)[:, 2] - 0.4, atol=0.02)
    assert dock._anchor_path == lap.source_path


def test_lap_from_the_grid_starts_left_of_zero_and_is_drawn(scene):
    """The first lap of a race: no travelled distance, 60 m of run to the line."""
    track, dock, bus, loader, _ = scene
    lap = make_lap(track, "race_start.csv", start_m=-60.0, length_m=LAP + 60.0, travelled=False)
    deliver(bus, loader, [lap])
    x, _z = dock._lines[lap.source_path].getData()
    assert x[0] == pytest.approx(-60.0)
    assert x[-1] == pytest.approx(LAP, abs=2.1)
    assert np.all(np.diff(x) > 0)


def test_cursor_dot_sits_on_the_lap_at_that_position(scene):
    track, dock, bus, loader, _ = scene
    lap = make_lap(track, "flying.csv", start_m=7.0)
    deliver(bus, loader, [lap])
    bus.cursor_moved.emit(400.0)
    assert dock._dot.isVisible()
    x, z = dock._dot.position()
    assert x == pytest.approx(400.0, abs=0.01)
    assert z == pytest.approx(track.at(400.0)[0, 2] - 0.4, abs=0.02)
    bus.cursor_left.emit()
    assert not dock._dot.isVisible()


def test_lap_that_cannot_be_placed_is_explained_not_raised(scene):
    """A basic OutSim capture has no distance; a broken file has no time."""
    track, dock, bus, loader, _ = scene
    good = make_lap(track, "good.csv")
    no_distance = make_lap(track, "basic_outsim.csv", ruler=False)
    no_distance.raw = no_distance.raw.drop(columns=["current_lap_dist_m"])
    no_time = make_lap(track, "broken.csv")
    no_time.raw = no_time.raw.drop(columns=["time_ms"])
    deliver(bus, loader, [good, no_distance, no_time])
    assert set(dock._lines) == {good.source_path}
    status = dock.status_text()
    assert (
        tr("{name} has no lap position, so it has no place on this axis.").format(
            name="basic_outsim.csv"
        )
        in status
    )
    assert "broken.csv" in status


def test_deselected_laps_are_forgotten(scene):
    track, dock, bus, loader, _ = scene
    first, second = make_lap(track, "a.csv"), make_lap(track, "b.csv", start_m=3.0)
    deliver(bus, loader, [first, second])
    assert set(dock._lines) == {first.source_path, second.source_path}
    bus.laps_selected.emit([second.source_path])
    assert set(dock._lines) == {second.source_path}
    assert set(dock._traces) == {second.source_path}
    assert set(dock._loaded) == {second.source_path}
    bus.laps_selected.emit([])
    assert not dock._lines and dock._anchor_path is None
    assert dock.status_text() == ""


# ---------------------------------------------------------------------------
# Where the meshes are looked for, and what the dock says
# ---------------------------------------------------------------------------


def test_meshes_are_looked_for_in_the_configured_lfs_folder(scene, tmp_path: Path):
    """Not in ``C:\\LFS``: wherever the user's LFS is."""
    track, _dock, _bus, _loader, _ = scene
    assert smx_search_dirs() == []  # no LFS known yet
    lfs = make_fake_lfs(tmp_path / "Games" / "Live for Speed")
    lfs_paths.set_lfs_dir(lfs)
    assert smx_search_dirs() == [lfs / "data" / "smx"]
    assert find_mesh_for_track("XX1") == MeshLookup(None, (lfs / "data" / "smx",))
    mesh = write_mesh(lfs / "data" / "smx", track)
    assert find_mesh_for_track("XX1").path == mesh
    # The official files are named after the environment, not the track.
    official = write_mesh(lfs / "data" / "smx", track, stem="Blackwood_3DH")
    assert find_mesh_for_track("BL2R").path == official


def test_status_says_no_lfs_folder_is_set(scene):
    track, dock, bus, loader, _ = scene
    deliver(bus, loader, [make_lap(track)])
    assert dock._side_view is not None and dock._side_view.terrain is None
    expected = tr(
        "Terrain off: no LFS folder is set (Tools → Configure LFS…), so the "
        "SMX mesh of {name} cannot be looked for."
    ).format(name="XX1")
    assert expected in dock.status_text()
    assert dock._status.isVisible()
    assert dock._envelope_item is None and dock._strip_item is None


def test_status_says_the_meshes_are_not_installed_and_where_they_go(scene, tmp_path: Path):
    """A normal LFS install has no ``.smx`` file at all."""
    track, dock, bus, loader, tables = scene
    lfs = make_fake_lfs(tmp_path / "LFS")
    lfs_paths.set_lfs_dir(lfs)
    tables["BL1"] = track.table_path  # the capture says Blackwood
    deliver(bus, loader, [make_lap(track, track_name="BL1")])
    expected = tr(
        "Terrain off: no SMX mesh of {name} in {folder}. LFS does not install "
        "these files: they are a separate download (lfs.net, Programmer, SMX "
        "meshes) to unpack into that folder."
    ).format(name="Blackwood", folder=lfs / "data" / "smx")
    assert expected in dock.status_text()
    assert len(dock._lines) == 1, "the lap is drawn all the same"


def test_mesh_unpacked_while_the_application_runs_is_picked_up(scene, tmp_path, monkeypatch):
    track, dock, bus, loader, _ = scene
    folder = tmp_path / "smx"
    folder.mkdir()
    _use_meshes_in(monkeypatch, folder)
    lap = make_lap(track)
    deliver(bus, loader, [lap])
    assert dock._envelope_item is None
    write_mesh(folder, track)
    deliver(bus, loader, [lap])  # the user selects the lap again
    assert tr("Reading the terrain of {name}…").format(name="XX1") in dock.status_text()
    assert dock.wait_until_idle()  # the mesh is read on a worker thread
    assert dock._envelope_item is not None
    assert tr("Terrain, surface and banking from {file}.").format(file="XX1.smx") in (
        dock.status_text()
    )


def test_unreadable_mesh_is_reported_in_the_dock_and_the_log(scene, tmp_path, monkeypatch, caplog):
    track, dock, bus, loader, _ = scene
    folder = tmp_path / "smx"
    folder.mkdir()
    bad = folder / "XX1.smx"
    bad.write_bytes(b"LFSSMX" + b"\x00" * 10)
    _use_meshes_in(monkeypatch, folder)
    with caplog.at_level("WARNING"):
        deliver(bus, loader, [make_lap(track)])
        assert dock.wait_until_idle()
    assert str(bad) in dock.status_text()
    assert any("XX1.smx" in r.getMessage() for r in caplog.records)
    assert len(dock._lines) == 1


def test_track_without_geometry_or_name_only_draws_the_laps(scene):
    track, dock, bus, loader, _ = scene
    unknown = make_lap(track, "elsewhere.csv", track_name="ZZ9")
    deliver(bus, loader, [unknown])
    assert len(dock._lines) == 1 and dock._side_view is None
    assert tr("No track geometry for {track}: only the laps are drawn.").format(track="ZZ9") in (
        dock.status_text()
    )
    nameless = make_lap(track, "nameless.csv", track_name=None)
    deliver(bus, loader, [nameless])
    assert tr("The capture does not say which track it is: only the laps are drawn.") in (
        dock.status_text()
    )


# ---------------------------------------------------------------------------
# Terrain, surface strip and banking
# ---------------------------------------------------------------------------


def test_surface_strip_is_one_row_of_pixels_along_the_distance():
    surface = np.array([0] * 10 + [3] * 10 + [-1] * 2, dtype=np.int16)
    rgba = surface_strip_rgba(surface)
    assert rgba.shape == (1, 22, 4)
    assert tuple(rgba[0, 0]) == (70, 70, 70, 220)  # asphalt
    assert tuple(rgba[0, 15]) == (80, 145, 80, 220)  # grass
    assert tuple(rgba[0, 21]) == (0, 0, 0, 0)  # nothing there


def test_surface_strip_runs_along_the_lap_not_across_it(scene, tmp_path, monkeypatch, qapp):
    """Asphalt on the first half of the lap, grass on the second.

    The strip used to be handed to pyqtgraph as a column: the classes were
    stacked on top of one another over the whole width.
    """
    track, dock, bus, loader, _ = scene
    folder = tmp_path / "smx"
    write_mesh(folder, track, road_colour=lambda s: GREY if s < 0.5 * LAP else GREEN)
    _use_meshes_in(monkeypatch, folder)
    deliver(bus, loader, [make_lap(track)])
    assert dock.wait_until_idle()
    strip = dock._strip_item
    assert strip is not None
    # As pyqtgraph sees it: many pixels wide, one pixel high.
    assert strip.height() == 1
    assert strip.width() > 100
    # As it is painted: grey over the first half of the lap, green over the second.
    qapp.processEvents()
    image = dock._plot.grab().toImage()
    in_data = strip.mapRectToParent(strip.boundingRect())  # the strip in plot coordinates
    assert in_data.left() <= 0.0 and in_data.right() >= LAP  # it spans the lap

    def colour_at(position_m: float):
        view_box = dock._plot.plotItem.vb
        scene_pt = view_box.mapViewToScene(QPointF(position_m, in_data.center().y()))
        c = image.pixelColor(dock._plot.mapFromScene(scene_pt))
        return c.red(), c.green(), c.blue()

    r, g, b = colour_at(0.25 * LAP)
    assert abs(r - g) < 12 and abs(g - b) < 12, f"asphalt half is not grey: {(r, g, b)}"
    assert min(r, g, b) > 45, f"asphalt half shows the background: {(r, g, b)}"
    r, g, b = colour_at(0.75 * LAP)
    assert g > r + 25 and g > b + 25, f"grass half is not green: {(r, g, b)}"


def test_terrain_band_strip_and_banking_are_drawn_from_the_mesh(scene, tmp_path, monkeypatch):
    track, dock, bus, loader, _ = scene
    folder = tmp_path / "smx"
    write_mesh(folder, track, cross_slope=0.06)
    _use_meshes_in(monkeypatch, folder)
    lap = make_lap(track, start_m=-40.0, length_m=LAP + 60.0)
    deliver(bus, loader, [lap])
    assert dock.wait_until_idle()
    view = dock._side_view
    assert view is not None and view.terrain is not None and view.terrain.has_terrain
    assert dock._envelope_item is not None and dock._strip_item is not None
    x_lo, z_lo = dock._env_lo.getData()
    x_hi, z_hi = dock._env_hi.getData()
    np.testing.assert_array_equal(x_lo, x_hi)
    # The track repeats under the part of the lap before the line and after the next one.
    assert x_lo[0] <= -40.0 and x_lo[-1] >= LAP + 20.0
    assert np.all(np.diff(x_lo) > 0)
    # The band brackets the road, which is 0.5 m under the path.
    road = track.at(x_lo)[:, 2] - 0.5
    assert np.all(z_lo <= road + 0.05) and np.all(z_hi >= road - 0.05)
    assert np.all(z_hi - z_lo < 1.5)
    # Banking: 6 % everywhere, on the right-hand axis.
    bx, banking_deg = dock._banking_item.getData()
    np.testing.assert_array_equal(bx, x_lo)
    np.testing.assert_allclose(banking_deg, math.degrees(math.atan(0.06)), atol=0.1)


# ---------------------------------------------------------------------------
# Blind crests: the lap is a loop
# ---------------------------------------------------------------------------


def test_flat_ring_has_no_blind_crest_at_the_end_of_the_lap(qapp, tmp_path, monkeypatch):
    """The last stations of every lap used to be marked on any track."""
    no_lfs_on_this_machine(monkeypatch)
    track = make_track(tmp_path, "XX3", radius=RADIUS, n_nodes=180, finish_node=40)
    monkeypatch.setattr(
        dock_module,
        "cached_track_geometry",
        lambda name: load_track_geometry(name, path=track.table_path),
    )
    view = build_track_side_view("XX3")
    assert view is not None and view.closed
    assert (view.visibility_m >= BLIND_CREST_SIGHT_M).all()
    bus, loader = SignalBus(), StubLoader()
    dock = TrackElevationDock(loader, bus)
    try:
        deliver(bus, loader, [make_lap(track)])
        assert dock._blind_apex_item is None
        assert "60" not in dock.status_text().split("\n")[0]
    finally:
        dispose(dock)


def test_crest_after_the_finish_line_is_marked_before_it(qapp, tmp_path, monkeypatch):
    """Sight lines continue past the line: the lap does not end there."""

    def bump(angle: np.ndarray) -> np.ndarray:
        along = (angle - 2.0 * math.pi * 40 / 180) * RADIUS  # metres after the finish line
        return 4.0 * np.exp(-(((along - 30.0) / 8.0) ** 2))

    no_lfs_on_this_machine(monkeypatch)
    track = make_track(tmp_path, "XX4", radius=RADIUS, n_nodes=180, finish_node=40, height=bump)
    monkeypatch.setattr(
        dock_module,
        "cached_track_geometry",
        lambda name: load_track_geometry(name, path=track.table_path),
    )
    view = build_track_side_view("XX4")
    assert view is not None
    before_the_line = view.s_m > LAP - 20.0
    assert before_the_line.sum() >= 3
    assert (view.visibility_m[before_the_line] < BLIND_CREST_SIGHT_M).all()
    bus, loader = SignalBus(), StubLoader()
    dock = TrackElevationDock(loader, bus)
    try:
        lap = make_lap(track, start_m=-50.0, length_m=LAP + 50.0)
        deliver(bus, loader, [lap])
        marks_x, marks_z = dock._blind_apex_item.getData()
        # The same stations are marked on the run to the line and a lap later.
        assert ((marks_x > -20.0) & (marks_x < 0.0)).sum() >= 3
        assert ((marks_x > LAP - 20.0) & (marks_x <= LAP)).sum() >= 3
        # The marks ride on the lap's own curve.
        lap_x, lap_z = dock._lines[lap.source_path].getData()
        np.testing.assert_allclose(marks_z, np.interp(marks_x, lap_x, lap_z), atol=1e-9)
        assert (
            tr("Orange triangles: blind crests (less than {metres} m of road in sight).").format(
                metres=60
            )
            in dock.status_text()
        )
    finally:
        dispose(dock)


def test_stations_repeat_every_lap_on_a_closed_track_only(tmp_path, monkeypatch):
    no_lfs_on_this_machine(monkeypatch)
    track = make_track(tmp_path, "XX5", radius=RADIUS, n_nodes=180, finish_node=40)
    monkeypatch.setattr(
        dock_module,
        "cached_track_geometry",
        lambda name: load_track_geometry(name, path=track.table_path),
    )
    view = build_track_side_view("XX5")
    assert view is not None
    placed = view.stations_over(-100.0, LAP + 100.0, margin_m=0.0)
    x, rows = placed[:, 0], placed[:, 1].astype(int)
    assert x[0] >= -100.0 and x[-1] <= LAP + 100.0
    assert np.all(np.diff(x) > 0)
    np.testing.assert_allclose(np.mod(x, view.lap_length_m), view.s_m[rows], atol=1e-6)
    assert rows.max() == view.s_m.size - 1 and rows.min() == 0
    # Never more than one extra lap on either side, however long the file.
    far = view.stations_over(-5 * LAP, 9 * LAP)
    assert far[0, 0] >= -LAP - 1.0 and far[-1, 0] <= 2 * LAP + 1.0
    # An open path is laid out once.
    from dataclasses import replace

    open_view = replace(view, closed=False)
    once = open_view.stations_over(-100.0, LAP + 100.0)
    assert once.shape[0] == view.s_m.size


# ---------------------------------------------------------------------------
# The real lap on the official mesh, when both are on the machine
# ---------------------------------------------------------------------------


def test_real_lap_on_the_official_blackwood_mesh(qapp, monkeypatch):
    from lfs_telemetry.telemetry.lap import LapTelemetry
    from lfs_telemetry.telemetry.replay import read_csv_dataframe

    pack = Path(
        os.environ.get(
            "LFS_RE_SMX_PACK_DIR",
            r"C:\Users\nuevo\AppData\Local\Temp\claude\s\247160283099\scratchpad\tracktmp_dl\extract",
        )
    )
    if not (pack / "Blackwood_3DH.smx").exists():
        pytest.skip(f"official SMX pack not unpacked in {pack}")
    csv = real_lap_csv("_lap00.csv")
    monkeypatch.setattr(dock_module, "smx_search_dirs", lambda: [pack])
    lap = LapTelemetry.from_dataframe(read_csv_dataframe(csv))
    lap.source_path = csv
    bus, loader = SignalBus(), StubLoader()
    dock = TrackElevationDock(loader, bus)
    try:
        deliver(bus, loader, [lap])
        assert dock.wait_until_idle()
        x, _z = dock._lines[csv].getData()
        assert x[0] == pytest.approx(-68.6, abs=0.5)  # from the grid
        view = dock._side_view
        assert view is not None and view.terrain is not None
        assert "Blackwood_3DH.smx" in dock.status_text()
        banking = np.abs(np.rad2deg(view.terrain.banking_rad))
        assert np.nanmax(banking) < 8.0 and np.isfinite(banking).mean() > 0.95
        band_x, _ = dock._env_lo.getData()
        assert band_x[0] <= -60.0, "the terrain is drawn under the run from the grid too"
        assert (view.visibility_m < BLIND_CREST_SIGHT_M).sum() <= 5
        assert (view.terrain.surface == geom3d.SURFACE_INDEX["asphalt"]).mean() > 0.8
    finally:
        dispose(dock)
