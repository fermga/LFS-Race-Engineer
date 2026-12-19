"""The elevation dock on a synthetic track, lap and mesh (ERR-29).

The track is a ring written as PTH bytes, the mesh a banked road around
it; no LFS install and no capture is read. The last test runs the dock on
the real lap and the official Blackwood mesh when both are on the machine.

The dock draws one profile, that of the track: the laps are not drawn one
by one (they coincide to the centimetre), so what used to be checked on
each lap's curve is checked on the profile.
"""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import numpy as np
import pytest

PySide6 = pytest.importorskip("PySide6")
pg = pytest.importorskip("pyqtgraph")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPointF  # noqa: E402

from lfs_telemetry import lfs_paths  # noqa: E402
from lfs_telemetry.studio.app import create_app  # noqa: E402
from lfs_telemetry.studio.i18n import tr  # noqa: E402
from lfs_telemetry.studio.signals import SignalBus  # noqa: E402
from lfs_telemetry.studio.theme import BLIND_CREST_COLOR  # noqa: E402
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
from lfs_telemetry.telemetry import corners as corners_module  # noqa: E402
from lfs_telemetry.telemetry.display import axis_range  # noqa: E402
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
    make_track_from,
    no_lfs_on_this_machine,
    write_mesh,
)
from tests.studio._workbook_fixtures import dispose  # noqa: E402
from tests.synth import real_lap_csv  # noqa: E402
from tests.track_builders import stadium_xyz  # noqa: E402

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
    monkeypatch.setattr(corners_module, "cached_track_geometry", geometry_of)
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
# One profile, on the lap ruler
# ---------------------------------------------------------------------------


def _profile(dock: TrackElevationDock) -> tuple[np.ndarray, np.ndarray]:
    item = dock._profile_item
    assert item is not None, "no profile is drawn"
    x, z = item.getData()
    return np.asarray(x), np.asarray(z)


def test_profile_of_the_track_is_drawn_over_the_stretch_the_lap_covers(scene):
    track, dock, bus, loader, _ = scene
    lap = make_lap(track, "flying.csv", start_m=7.0)
    deliver(bus, loader, [lap])
    x, z = _profile(dock)
    assert x[0] <= 7.0 and x[-1] >= 7.0 + LAP - 2.1
    assert x[0] >= 7.0 - 31.0 and x[-1] <= 7.0 + LAP + 31.0, "the lap and a little either side"
    assert np.all(np.diff(x) > 0)
    # It is the height of the track's own path, not that of the car on it
    # (the lap fixture rides 0.4 m below the path).
    np.testing.assert_allclose(z, track.at(x)[:, 2], atol=0.02)
    assert dock._anchor_path == lap.source_path


def test_three_laps_are_one_profile_not_three_lines_on_top_of_each_other(scene, qapp):
    track, dock, bus, loader, _ = scene
    laps = [make_lap(track, f"lap{n}.csv", height_offset=-0.4 + 0.01 * n) for n in range(3)]
    deliver(bus, loader, laps)
    assert dock.stats["profile"] == 1
    curves = [
        item
        for item in dock._plot.plotItem.items
        if isinstance(item, pg.PlotCurveItem | pg.PlotDataItem) and item.isVisible()
    ]
    assert curves == [dock._profile]
    # Dropping a lap, or picking another of the same track, draws nothing anew.
    deliver(bus, loader, laps[:2])
    deliver(bus, loader, [laps[2], laps[0]])
    assert dock.stats["profile"] == 1


def test_lap_from_the_grid_starts_left_of_zero_and_is_drawn(scene):
    """The first lap of a race: no travelled distance, 60 m of run to the line."""
    track, dock, bus, loader, _ = scene
    lap = make_lap(track, "race_start.csv", start_m=-60.0, length_m=LAP + 60.0, travelled=False)
    deliver(bus, loader, [lap])
    x, z = _profile(dock)
    assert x[0] <= -60.0 and x[-1] >= LAP - 2.1
    assert np.all(np.diff(x) > 0)
    # The track repeats under the run to the line: the same hill, a lap earlier.
    np.testing.assert_allclose(z, track.at(x)[:, 2], atol=0.02)


def test_cursor_dot_sits_on_the_profile_at_that_position(scene):
    track, dock, bus, loader, _ = scene
    lap = make_lap(track, "flying.csv", start_m=7.0)
    deliver(bus, loader, [lap])
    bus.cursor_moved.emit(400.0)
    assert dock._dot.isVisible()
    x, z = dock._dot.position()
    assert x == pytest.approx(400.0, abs=0.01)
    assert z == pytest.approx(track.at(400.0)[0, 2], abs=0.02)
    bus.cursor_left.emit()
    assert not dock._dot.isVisible()


def test_laps_that_cannot_be_placed_do_not_stop_the_profile_and_are_explained_when_alone(scene):
    """A basic OutSim capture has no distance; a broken file has no time."""
    track, dock, bus, loader, _ = scene
    good = make_lap(track, "good.csv")
    no_distance = make_lap(track, "basic_outsim.csv", ruler=False)
    no_distance.raw = no_distance.raw.drop(columns=["current_lap_dist_m"])
    no_time = make_lap(track, "broken.csv")
    no_time.raw = no_time.raw.drop(columns=["time_ms"])
    deliver(bus, loader, [no_distance, good, no_time])
    # The profile is that of the track: one lap that has a place on it is enough,
    # and the two that have none are nothing the reader of the profile must know.
    assert dock._profile_item is not None and dock._anchor_path == good.source_path
    assert "basic_outsim.csv" not in dock.status_text() and "broken.csv" not in dock.status_text()
    # On their own they give no profile, and the dock says why.
    deliver(bus, loader, [no_distance, no_time])
    assert dock._profile_item is None and dock._anchor_path is None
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
    assert dock._anchor_path == first.source_path and dock._profile_item is not None
    bus.laps_selected.emit([second.source_path])
    assert dock._anchor_path == second.source_path and dock._profile_item is not None
    assert set(dock._traces) == {second.source_path}
    assert set(dock._loaded) == {second.source_path}
    bus.laps_selected.emit([])
    assert dock._profile_item is None and dock._anchor_path is None
    assert dock.status_text() == "" and dock.legend_text() == ""
    assert dock.corner_ticks() == [] and dock.mark_lines() == []


def test_height_axis_is_in_metres_on_the_range_the_display_rules_give(scene, qapp):
    """A hill of 6 m either side of zero: -8 to 8, not whatever the data happens to span."""
    track, dock, bus, loader, _ = scene
    deliver(bus, loader, [make_lap(track)])
    qapp.processEvents()
    _x, z = _profile(dock)
    low, high = axis_range([("track_z_m", z)])
    (_x0, _x1), (y0, y1) = dock._plot.getViewBox().viewRange()
    assert (low, high) == (-8.0, 8.0)
    assert y0 == pytest.approx(low)
    # The finish line is named above the profile: a tenth of headroom for it.
    assert y1 == pytest.approx(high + 0.1 * (high - low))
    left = dock._plot.getAxis("left")
    assert "[m]" in left.labelText
    # A mark every 2 m and a line at each: not a line every half metre.
    assert left.tickSpacing(y0, y1, 400.0) == [(2.0, 0), (2.0, 0)]
    # Zoomed in by the user, the marks follow the zoom again.
    dock._on_zoomed_by_user()
    assert left.tickSpacing(0.0, 1.0, 400.0)[0][0] < 1.0
    # No banking to read: no axis for it.
    assert not dock._banking_axis.isVisible() and dock._banking_item is None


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
        "Terrain off: no SMX mesh of {name} in {folder} (a separate download from "
        "lfs.net, see the manual)."
    ).format(name="Blackwood", folder=lfs / "data" / "smx")
    assert dock.status_text() == expected, "one line: what is missing and where it goes"
    assert dock._profile_item is not None, "the profile is drawn all the same"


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
    # Nothing left for the user to do: the line under the plot goes away, and
    # the legend says where the terrain comes from to whoever asks it.
    assert dock.status_text() == "" and not dock._status.isVisible()
    assert dock._legend.toolTip() == tr("Terrain, surface and banking from {file}.").format(
        file="XX1.smx"
    )
    assert tr("ground within 25 m of the track") in dock.legend_text()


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
    assert dock._profile_item is not None


def test_track_without_geometry_or_name_gets_the_profile_of_its_first_lap(scene):
    track, dock, bus, loader, _ = scene
    unknown = make_lap(track, "elsewhere.csv", track_name="ZZ9", start_m=7.0)
    deliver(bus, loader, [unknown])
    assert dock._side_view is None
    x, z = _profile(dock)
    assert x[0] == pytest.approx(7.0) and x[-1] == pytest.approx(7.0 + LAP, abs=2.1)
    # The height the car drove at: the lap fixture rides 0.4 m below the path.
    np.testing.assert_allclose(z, track.at(x)[:, 2] - 0.4, atol=0.02)
    # Nothing the user can do about a track the application does not know.
    assert dock.status_text() == ""
    bus.cursor_moved.emit(400.0)
    assert dock._dot.position() == pytest.approx((400.0, track.at(400.0)[0, 2] - 0.4), abs=0.02)
    nameless = make_lap(track, "nameless.csv", track_name=None)
    deliver(bus, loader, [nameless])
    assert dock._profile_item is not None and dock.status_text() == ""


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
    # The axis of the banking is there because there is banking to read on it.
    assert dock._banking_axis.isVisible()
    for entry in (tr("banking (right-hand axis)"), tr("asphalt"), tr("grass")):
        assert entry in dock.legend_text()
    # Another track, without a mesh: the axis goes with the banking.
    deliver(bus, loader, [make_lap(track, "elsewhere.csv", track_name="ZZ9")])
    assert dock._banking_item is None and not dock._banking_axis.isVisible()
    assert dock.legend_text() == "" and dock._legend.isHidden()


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
        assert dock.legend_text() == "" and dock._legend.isHidden()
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
        # The marks ride on the profile that is drawn.
        profile_x, profile_z = _profile(dock)
        np.testing.assert_allclose(marks_z, np.interp(marks_x, profile_x, profile_z), atol=1e-9)
        # They are explained where they are: on the edge of the plot, in their colour.
        explained = tr("blind crest (less than {metres} m of road in sight)").format(metres=60)
        assert dock.legend_text() == f"▼ {explained}"
        assert f"color:{BLIND_CREST_COLOR}" in dock._legend.text()
        assert not dock._legend.isHidden()  # the dock itself is not on screen in this test
        assert "60" not in dock.status_text()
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
# Corner numbers along the top, finish line and sector lines
# ---------------------------------------------------------------------------

STRAIGHT = 400.0
BEND = 50.0


@pytest.fixture
def stadium(qapp, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Two straights and two hairpins, the finish line 100 m down the first straight."""
    no_lfs_on_this_machine(monkeypatch)
    track = make_track_from(tmp_path, "ST1", stadium_xyz(STRAIGHT, BEND, 5.0), finish_node=20)

    def geometry_of(name: str):
        return load_track_geometry(name, path=track.table_path) if name == "ST1" else None

    monkeypatch.setattr(dock_module, "cached_track_geometry", geometry_of)
    monkeypatch.setattr(corners_module, "cached_track_geometry", geometry_of)
    bus, loader = SignalBus(), StubLoader()
    dock = TrackElevationDock(loader, bus)
    dock.resize(900, 420)
    dock.show()
    yield track, dock, bus, loader
    dispose(dock)


def test_corner_numbers_run_along_the_top_edge_at_the_apexes(stadium, qapp):
    """Outside the data, where the profile can be read against the map."""
    track, dock, bus, loader = stadium
    lap = make_lap(track)
    deliver(bus, loader, [lap])
    qapp.processEvents()
    found = corners_module.corners_of(lap)
    assert len(found) == 2
    ticks = dock.corner_ticks()
    assert [text for _at, text in ticks] == ["1", "2"]
    assert [at for at, _text in ticks] == pytest.approx([c.apex_m for c in found])
    top = dock._plot.getAxis("top")
    assert top.isVisible() and top is dock._corner_axis
    # A lap from the grid sees the last corner twice: before the line and a lap later.
    length = track.lap_length_m
    from_the_grid = make_lap(track, "grid.csv", start_m=-180.0, length_m=length + 180.0)
    deliver(bus, loader, [from_the_grid])
    ticks = dock.corner_ticks()
    assert [text for _at, text in ticks] == ["2", "1", "2"]
    assert ticks[0][0] == pytest.approx(found[1].apex_m - length)
    # No lap, no corners: the axis is not left there empty.
    bus.laps_selected.emit([])
    assert not top.isVisible()


def test_finish_line_and_sector_lines_are_drawn_and_named(stadium, qapp):
    track, dock, bus, loader = stadium
    length = track.lap_length_m
    lap = make_lap(track, start_m=-40.0, length_m=length + 40.0)  # 40 m/s; the line after 1 s
    lap.raw["ctx_view_last_split1_ms"] = 6_000.0
    lap.raw["ctx_view_last_split2_ms"] = 15_000.0
    deliver(bus, loader, [lap])
    qapp.processEvents()
    lines = dock.mark_lines()
    assert [name for _at, name in lines] == [tr("Finish"), "S1", "S2", tr("Finish")]
    assert [at for at, _name in lines] == pytest.approx([0.0, 240.0, 600.0, length], abs=2.5)
    shown = [line for line in dock._mark_lines if line.isVisible()]
    assert len(shown) == 4
    assert [line.label.format for line in shown] == [name for _at, name in lines]
    assert dock.stats["marks"] == 1
    # The cursor, and the same lap delivered again, draw none of it anew.
    bus.cursor_moved.emit(100.0)
    loader.lap_loaded.emit(lap.source_path, lap)
    assert dock.stats["marks"] == 1 and dock.stats["items_created"] == 4


def test_a_zoom_is_kept_until_a_double_click_shows_the_whole_profile_again(stadium, qapp):
    track, dock, bus, loader = stadium
    deliver(bus, loader, [make_lap(track, "a.csv")])
    qapp.processEvents()
    view_box = dock._plot.getViewBox()
    fitted = view_box.viewRange()
    view_box.setRange(xRange=(100.0, 200.0), yRange=(-1.0, 1.0), padding=0)
    dock._on_zoomed_by_user()  # what the wheel and a drag report
    deliver(bus, loader, [make_lap(track, "b.csv", start_m=3.0)])  # another lap of the track
    assert view_box.viewRange()[0] == pytest.approx([100.0, 200.0])

    class DoubleClick:
        def double(self) -> bool:
            return True

        def accept(self) -> None:
            pass

    dock._on_plot_clicked(DoubleClick())
    assert view_box.viewRange()[0] == pytest.approx(fitted[0], abs=5.0)
    assert view_box.viewRange()[1] == pytest.approx(fitted[1])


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
        x, _z = _profile(dock)
        assert -100.0 < x[0] <= -68.0  # from the grid, and the track a little before it
        view = dock._side_view
        assert view is not None and view.terrain is not None
        assert "Blackwood_3DH.smx" in dock._legend.toolTip() and dock.status_text() == ""
        banking = np.abs(np.rad2deg(view.terrain.banking_rad))
        assert np.nanmax(banking) < 8.0 and np.isfinite(banking).mean() > 0.95
        band_x, _ = dock._env_lo.getData()
        assert band_x[0] <= -60.0, "the terrain is drawn under the run from the grid too"
        assert (view.visibility_m < BLIND_CREST_SIGHT_M).sum() <= 5
        assert (view.terrain.surface == geom3d.SURFACE_INDEX["asphalt"]).mean() > 0.8
    finally:
        dispose(dock)
