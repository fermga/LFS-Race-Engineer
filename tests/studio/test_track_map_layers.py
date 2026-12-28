"""What the track-map dock draws for a lap, and what it says when it cannot.

Synthetic tracks (a ring, a stadium) with their PTH and racing-line table
in a temporary folder. No real LFS, no capture.
"""

from __future__ import annotations

import ast
import math
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

PySide6 = pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QWheelEvent  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

from lfs_telemetry.studio import widgets  # noqa: E402
from lfs_telemetry.studio.app import create_app  # noqa: E402
from lfs_telemetry.studio.i18n import _ES, tr  # noqa: E402
from lfs_telemetry.studio.signals import SignalBus  # noqa: E402
from lfs_telemetry.studio.theme import CURSOR_COLOR, MAP_FINISH_COLOR  # noqa: E402
from lfs_telemetry.studio.widgets import track_map_dock as dock_module  # noqa: E402
from lfs_telemetry.studio.widgets.track_map_dock import (  # noqa: E402
    LAYER_CORNERS,
    LAYER_EDGES,
    LAYER_PICTURE,
    LAYER_REFERENCE,
    LAYER_SECTORS,
    TrackMapDock,
)
from lfs_telemetry.telemetry.lap import LapTelemetry  # noqa: E402
from lfs_telemetry.telemetry.map_style import (  # noqa: E402
    MAP_PIT_WIDTH_M,
    MAP_RGBA,
    MAP_SECTOR_COLORS,
)
from lfs_telemetry.telemetry.track import loader as loader_module  # noqa: E402
from tests.studio._dock_fixtures import (  # noqa: E402
    StubLoader,
    deliver,
    make_lap,
    make_track,
    make_track_folders,
    make_track_from,
)
from tests.studio._workbook_fixtures import dispose  # noqa: E402
from tests.track_builders import build_pth, circle_xyz, stadium_xyz  # noqa: E402

RADIUS = 100.0
LAP = 2.0 * math.pi * RADIUS
HALF_WIDTH = 5.0

ALL_LAYERS = (LAYER_PICTURE, LAYER_EDGES, LAYER_CORNERS, LAYER_SECTORS, LAYER_REFERENCE)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def tables(monkeypatch: pytest.MonkeyPatch) -> dict[str, Path]:
    """More tables that the application "ships", next to the real ones: each scene adds its own."""
    known: dict[str, Path] = {}
    shipped = loader_module.find_racing_line_csv
    monkeypatch.setattr(
        loader_module,
        "find_racing_line_csv",
        lambda name: known.get(name.upper()) or shipped(name),
    )
    return known


@pytest.fixture
def scene(qapp, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, tables):
    """An isolated profile containing XX1.pth."""
    profile = make_track_folders()
    track = make_track(profile / "smx", "XX1", radius=RADIUS, n_nodes=120, finish_node=30)
    # The racing-line table ships with the application, not with LFS.
    tables["XX1"] = track.table_path
    bus, loader = SignalBus(), StubLoader()
    dock = TrackMapDock(loader, bus)
    dock.resize(600, 600)
    yield track, profile, dock, bus, loader
    dispose(dock)


def _greyed_with(dock: TrackMapDock, layer: str, reason: str) -> bool:
    """Is ``layer`` greyed in the menu, with ``reason`` as its tooltip?"""
    action = dock.layer_action(layer)
    return (
        not action.isEnabled()
        and action.toolTip() == reason
        and dock.layer_problem(layer) == reason
    )


# ---------------------------------------------------------------------------
# The optional road profile
# ---------------------------------------------------------------------------


def test_the_road_is_drawn_for_a_mod_without_an_ai_file(scene):
    track, _profile, dock, bus, loader = scene
    deliver(bus, loader, [make_lap(track, car="DBF12E")])
    assert dock.layer_action(LAYER_EDGES).isEnabled()
    assert dock._outline.isVisible() and dock.layer_problem(LAYER_EDGES) == ""


def test_a_pth_added_to_the_profile_is_used_without_a_restart(scene, tables):
    track, profile, dock, bus, loader = scene
    tables.clear()  # a track that the application has no table of
    pth = profile / "smx" / "XX1.pth"
    content = pth.read_bytes()
    pth.unlink()
    lap = make_lap(track, car="XFG")
    deliver(bus, loader, [lap])
    assert _greyed_with(
        dock,
        LAYER_EDGES,
        tr("Track edges not drawn: there is no {file} in {folder}.").format(
            file="XX1.pth", folder=profile / "smx"
        ),
    )
    assert not dock._outline.isVisible()
    pth.write_bytes(content)
    deliver(bus, loader, [lap])
    assert dock.layer_action(LAYER_EDGES).isEnabled()
    assert dock._outline.isVisible() and dock.layer_problem(LAYER_EDGES) == ""


def test_pit_guide_follows_the_edges_layer_and_the_same_source_as_the_road(scene):
    _track, profile, dock, _bus, _loader = scene
    guide = dock._outline.pit_lanes
    for code in ("RO1", "AU3", "BL1"):
        dock._sync_outline(code)
        dock._sync_layers()
        assert guide.isVisible() == (code != "AU3")
        assert guide.path().isEmpty() == (code == "AU3")
        if guide.isVisible():
            assert dock._outline_bounds.contains(guide.path().boundingRect())
    assert guide.pen().widthF() == MAP_PIT_WIDTH_M
    assert guide.pen().color().getRgb() == MAP_RGBA["pitLane"]
    assert dock._outline.pit_guide.pen().color().getRgb() == MAP_RGBA["pitGuide"]
    dock.layer_action(LAYER_EDGES).setChecked(False)
    assert not guide.isVisible()
    dock.layer_action(LAYER_EDGES).setChecked(True)
    assert guide.isVisible()

    # A local BL1 with two widely separated branches must replace the
    # bundled guide. Neither branch belongs to the circular lap ruler.
    main = circle_xyz(100.0, 120)
    first = np.array([[200, 0, 0], [200, 50, 0]], dtype=float)
    second = np.array([[-200, 50, 0], [-200, 0, 0]], dtype=float)
    (profile / "smx" / "BL1.pth").write_bytes(
        build_pth(main, pit0_xyz=first, pit1_xyz=second, finish_node=0)
    )
    dock._sync_outline("BL1")
    dock._sync_layers()
    path = guide.path()
    assert path.elementCount() == 4 and path.elementAt(2).isMoveTo()
    np.testing.assert_array_equal(dock._pit_xy, np.vstack((first, second))[:, :2])
    assert dock._outline_bounds.left() == -200 - MAP_PIT_WIDTH_M / 2
    assert dock._outline_bounds.right() == 200 + MAP_PIT_WIDTH_M / 2
    assert dock._track_axis.lap_length_m == pytest.approx(LAP, abs=0.1)


def test_corrupt_pth_is_reported_but_the_lap_is_shown(scene, caplog):
    track, profile, dock, bus, loader = scene
    (profile / "smx" / "XX1.pth").write_bytes(b"SRPATH" + b"\x00" * 20)
    with caplog.at_level("WARNING"):
        deliver(bus, loader, [make_lap(track)])
    assert len(dock._lines) == 1
    assert not dock._outline.isVisible()
    assert not dock.layer_action(LAYER_EDGES).isEnabled() and dock.layer_problem(LAYER_EDGES)
    assert any("edges of XX1 not drawn" in record.getMessage() for record in caplog.records)


def test_no_lap_nothing_is_greyed_and_nothing_to_explain(scene):
    _track, _lfs, dock, bus, _loader = scene
    bus.laps_selected.emit([])
    for layer in ALL_LAYERS:
        action = dock.layer_action(layer)
        assert dock.layer_problem(layer) == "" and action.isEnabled()
        # Qt gives an action without a tooltip its own text as one.
        assert action.toolTip() in ("", action.text())


def test_a_lap_that_does_not_say_its_track_greys_what_belongs_to_a_track(scene):
    track, _profile, dock, bus, loader = scene
    deliver(bus, loader, [make_lap(track, "nameless.csv", track_name=None)])
    assert len(dock._lines) == 1
    reason = tr("The capture does not say which track it is.")
    for layer in (LAYER_PICTURE, LAYER_EDGES, LAYER_REFERENCE):
        assert _greyed_with(dock, layer, reason)
    # The lap itself still says where its corners and its finish line are.
    assert dock.layer_action(LAYER_CORNERS).isEnabled()
    assert dock.layer_action(LAYER_SECTORS).isEnabled()


# ---------------------------------------------------------------------------
# Laps and the cursor
# ---------------------------------------------------------------------------


def test_first_race_lap_is_drawn(scene):
    """LFS reports no distance travelled on the first lap of a race.

    The map used to take its positions from that column and drew nothing.
    """
    track, _lfs, dock, bus, loader = scene
    lap = make_lap(track, "race_lap1.csv", start_m=-40.0, length_m=LAP + 40.0, travelled=False)
    deliver(bus, loader, [lap])
    assert set(dock._lines) == {lap.source_path}
    x, y = dock._lines[lap.source_path].getData()
    np.testing.assert_allclose(np.hypot(x, y), RADIUS, atol=0.05)
    assert dock._anchor_path == lap.source_path
    assert dock._btn_play.isEnabled()


def test_cursor_dot_is_where_the_car_was_at_that_lap_position(scene):
    track, _lfs, dock, bus, loader = scene
    lap = make_lap(track, start_m=-40.0, length_m=LAP + 40.0)
    deliver(bus, loader, [lap])
    for position in (-25.0, 0.0, 123.4, LAP - 5.0):
        bus.cursor_moved.emit(position)
        assert dock._dot.isVisible()
        expected = track.at(position)[0]
        assert dock._dot.position() == pytest.approx((expected[0], expected[1]), abs=0.02)
    bus.cursor_left.emit()
    assert not dock._dot.isVisible()


def test_lap_without_any_distance_is_still_drawn(scene, tables):
    """A basic OutSim capture: no place on the distance axis, but a path."""
    track, profile, dock, bus, loader = scene
    # Without a PTH or a table the missing lap distance cannot be reconstructed.
    (profile / "smx" / "XX1.pth").unlink()
    tables.clear()
    lap = make_lap(track, "basic.csv", ruler=False)
    lap.raw = lap.raw.drop(columns=["current_lap_dist_m"])
    deliver(bus, loader, [lap])
    assert set(dock._lines) == {lap.source_path}
    bus.cursor_moved.emit(100.0)  # metres mean nothing on this lap
    assert not dock._dot.isVisible()
    # Nothing says where on the lap its marks would go: the two layers say so.
    no_place = tr("this lap has no lap position to place them with")
    assert _greyed_with(
        dock, LAYER_CORNERS, tr("Corner numbers not drawn: {reason}.").format(reason=no_place)
    )
    assert _greyed_with(
        dock,
        LAYER_SECTORS,
        tr("Finish line and sectors not drawn: {reason}.").format(reason=no_place),
    )


def test_broken_lap_does_not_stop_the_others(scene):
    track, _lfs, dock, bus, loader = scene
    good = make_lap(track, "good.csv")
    broken = make_lap(track, "broken.csv")
    broken.raw = broken.raw.drop(columns=["time_ms"])
    deliver(bus, loader, [broken, good])
    assert set(dock._lines) == {good.source_path}
    assert dock._anchor_path == good.source_path


def test_cursor_dot_has_the_cursor_colour(scene):
    _track, _lfs, dock, _bus, _loader = scene
    assert dock._dot.colour == CURSOR_COLOR
    assert dock._dot.brush().color().name() == CURSOR_COLOR


# ---------------------------------------------------------------------------
# The layers of the track
# ---------------------------------------------------------------------------


def test_theoretical_line_comes_from_the_bundled_table(scene):
    track, _lfs, dock, bus, loader = scene
    dock.layer_action(LAYER_REFERENCE).setChecked(True)
    deliver(bus, loader, [make_lap(track)])
    assert dock._rline_item is not None
    x, y = dock._rline_item.getData()
    # On this round track the widest way is a metre from the outer edge.
    np.testing.assert_allclose(np.hypot(x, y), RADIUS + HALF_WIDTH - 1, atol=0.1)
    assert (x[-1], y[-1]) == (x[0], y[0])
    assert dock.layer_problem(LAYER_REFERENCE) == ""
    # A track the application has no table for: no line, and the menu says why.
    deliver(bus, loader, [make_lap(track, "other.csv", track_name="ZZ9")])
    assert dock._rline_item is None
    assert _greyed_with(
        dock,
        LAYER_REFERENCE,
        tr("Theoretical line unavailable for {track}.").format(track="ZZ9"),
    )


def test_a_table_replaced_while_studio_is_open_moves_the_theoretical_line(scene, tmp_path):
    """The map went by the name of the file: it drew the line of the old one until the track changed."""
    track, _lfs, dock, bus, loader = scene
    dock.layer_action(LAYER_REFERENCE).setChecked(True)
    deliver(bus, loader, [make_lap(track)])
    wide = make_track(tmp_path / "wide", "XX1", radius=2 * RADIUS, n_nodes=120, finish_node=30)
    os.replace(wide.table_path, track.table_path)

    deliver(bus, loader, [make_lap(track, "next.csv")])

    x, y = dock._rline_item.getData()
    np.testing.assert_allclose(np.hypot(x, y), 2 * RADIUS + HALF_WIDTH - 1, atol=0.1)


def test_road_edges_come_from_the_pth_file_of_lfs(scene):
    """Two thin lines either side of the laps, 5 m from the middle of this road."""
    track, _profile, dock, bus, loader = scene
    deliver(bus, loader, [make_lap(track)])
    assert dock._outline.isVisible() and dock.stats["outline"] == 1
    road = dock._outline.path().boundingRect()
    reach = RADIUS + HALF_WIDTH
    assert (road.left(), road.right()) == pytest.approx((-reach, reach), abs=0.3)
    assert (road.top(), road.bottom()) == pytest.approx((-reach, reach), abs=0.3)
    # The tarmac is the ring between the two edges, not the disc inside it.
    assert dock._outline.path().contains(QPointF(RADIUS, 0.0))
    assert not dock._outline.path().contains(QPointF(0.0, 0.0))
    assert dock.layer_problem(LAYER_EDGES) == ""
    dock.layer_action(LAYER_EDGES).setChecked(False)
    assert not dock._outline.isVisible()
    # Another lap of the same track: the file is not read again.
    deliver(bus, loader, [make_lap(track, "again.csv", start_m=4.0)])
    assert dock.stats["outline"] == 1


def test_a_track_whose_pth_is_not_in_the_lfs_folder_has_no_edges_and_says_so(scene):
    track, profile, dock, bus, loader = scene
    deliver(bus, loader, [make_lap(track, "elsewhere.csv", track_name="ZZ9")])
    assert not dock._outline.isVisible()
    assert _greyed_with(
        dock,
        LAYER_EDGES,
        tr("Track edges not drawn: there is no {file} in {folder}.").format(
            file="ZZ9.pth", folder=profile / "smx"
        ),
    )
    assert len(dock._lines) == 1, "the laps alone"


def test_picture_of_the_environment_is_placed_by_its_calibration(scene):
    """One metre per pixel, centred on the world origin, north up."""
    track, _lfs, dock, bus, loader = scene
    deliver(bus, loader, [make_lap(track, track_name="BL1")])
    assert dock.wait_until_idle()  # the picture is decoded on a worker thread
    item = dock._overlay_item
    assert item is not None, "the bundled picture of Blackwood should be on the map"
    rect = item.world_rect()
    assert (rect.left(), rect.right()) == pytest.approx((-1280.0, 1280.0))
    assert (rect.top(), rect.bottom()) == pytest.approx((-1280.0, 1280.0))
    assert dock.layer_problem(LAYER_PICTURE) == ""
    # An environment without a picture: nothing drawn, and the menu says why.
    deliver(bus, loader, [make_lap(track, "la.csv", track_name="LA1")])
    assert dock._overlay_item is None
    assert _greyed_with(
        dock,
        LAYER_PICTURE,
        tr("No track image is bundled for environment '{env}'.").format(env="LA"),
    )


def test_picture_that_cannot_be_decoded_is_reported(scene, tmp_path, monkeypatch, caplog):
    track, _lfs, dock, bus, loader = scene
    broken = tmp_path / "BL.png"
    broken.write_bytes(b"this is not a picture")
    monkeypatch.setattr(dock_module, "find_overlay_image", lambda env: broken)
    with caplog.at_level("WARNING"):
        deliver(bus, loader, [make_lap(track, track_name="BL1")])
        assert dock.wait_until_idle()
    assert dock._overlay_item is None
    assert _greyed_with(
        dock,
        LAYER_PICTURE,
        tr("Track picture not shown: {file} could not be read.").format(file=broken),
    )
    assert any(str(broken) in r.getMessage() for r in caplog.records)
    assert len(dock._lines) == 1


def test_picture_is_not_decoded_while_its_layer_is_off(scene):
    track, _lfs, dock, bus, loader = scene
    dock.layer_action(LAYER_PICTURE).setChecked(False)
    deliver(bus, loader, [make_lap(track, track_name="BL1")])
    assert dock.wait_until_idle()
    assert dock._overlay_item is None and dock.stats["picture_decodes"] == 0
    assert dock.layer_action(LAYER_PICTURE).isEnabled()
    dock.layer_action(LAYER_PICTURE).setChecked(True)
    assert dock.wait_until_idle()
    assert dock._overlay_item is not None and dock.stats["picture_decodes"] == 1


# ---------------------------------------------------------------------------
# The view: fitted to the track, a scale bar, no axes
# ---------------------------------------------------------------------------


def _view(dock: TrackMapDock) -> QRectF:
    (x0, x1), (y0, y1) = dock._plot.getViewBox().viewRange()
    return QRectF(x0, y0, x1 - x0, y1 - y0)


def test_the_view_is_fitted_to_the_road_with_a_small_margin(scene, qapp):
    track, _profile, dock, bus, loader = scene
    dock.show()
    deliver(bus, loader, [make_lap(track)])
    qapp.processEvents()
    assert dock._outline.isVisible()
    seen = _view(dock)
    road = 2.0 * (RADIUS + HALF_WIDTH)
    assert seen.contains(QRectF(-road / 2, -road / 2, road, road))
    # The road takes most of the shorter side of the view; the rest is margin.
    assert 0.80 <= road / min(seen.width(), seen.height()) <= 0.92
    # Metres are metres both ways.
    pixels = dock._plot.getViewBox().viewPixelSize()
    assert pixels[0] == pytest.approx(pixels[1], rel=1e-3)


def test_the_track_sets_the_zoom_not_the_picture_under_it(scene, qapp, monkeypatch):
    """Blackwood's picture is 2.5 km wide; the laps on it here are a ring of 200 m."""
    # Use only the environment picture, without the real BL1 road around this synthetic lap.
    monkeypatch.setattr(dock_module, "cached_track_geometry", lambda _track: None)
    track, _lfs, dock, bus, loader = scene
    dock.show()
    deliver(bus, loader, [make_lap(track, track_name="BL1")])
    assert dock.wait_until_idle()
    qapp.processEvents()
    assert dock._overlay_item is not None
    seen = _view(dock)
    laps = 2.0 * RADIUS
    assert seen.contains(QRectF(-laps / 2, -laps / 2, laps, laps))
    assert 0.80 <= laps / min(seen.width(), seen.height()) <= 0.92
    assert seen.width() < 0.2 * dock._overlay_item.world_rect().width()


def test_zoom_buttons_keep_the_map_centred_and_leave_the_laps_alone(scene, qapp):
    track, _profile, dock, bus, loader = scene
    dock.show()
    plus, minus = dock._zoom_in_button, dock._zoom_out_button
    assert plus.isVisible() and minus.isVisible()
    assert not plus.isEnabled() and not minus.isEnabled()
    assert (plus.accessibleName(), minus.accessibleName()) == (tr("Zoom in"), tr("Zoom out"))
    laps = [make_lap(track, name) for name in ("a.csv", "b.csv")]
    deliver(bus, loader, laps)
    dock.follow_study(laps[1].source_path)
    qapp.processEvents()
    fitted = _view(dock)
    assert dock._zoom_level() == pytest.approx(1.0)
    assert plus.isEnabled() and not minus.isEnabled()
    lines, paint = dict(dock._lines), dock._paint
    plus.click()
    assert minus.isEnabled() and _view(dock).width() < fitted.width()
    assert _view(dock).center().toTuple() == pytest.approx(fitted.center().toTuple())
    minus.click()
    assert _view(dock).width() == pytest.approx(fitted.width())
    assert not minus.isEnabled()
    for _ in range(25):
        plus.click()
    assert not plus.isEnabled()
    assert dock._zoom_level() == pytest.approx(dock_module._MAX_ZOOM)
    dock._fit_button.click()
    assert plus.isEnabled() and not minus.isEnabled()
    assert _view(dock).width() == pytest.approx(fitted.width())
    assert dock._lines == lines and dock._paint is paint
    assert dock._painted_path == laps[1].source_path
    bus.laps_selected.emit([])
    assert not plus.isEnabled() and not minus.isEnabled()


def test_resizing_refits_the_label_margin_only_in_automatic_mode(scene, qapp):
    track, _profile, dock, bus, loader = scene
    dock.show()
    deliver(bus, loader, [make_lap(track)])
    for height in (480, 710, 530):
        dock.resize(600, height)
        qapp.processEvents()
        assert dock._zoom_level() == pytest.approx(1.0)
    dock._zoom_in_button.click()
    dock._zoom_in_button.click()
    dock.resize(600, 580)
    qapp.processEvents()
    assert not any(dock._plot.getViewBox().autoRangeEnabled())
    assert dock._zoom_level() > 1.0
    dock.fit_track()
    assert dock._zoom_level() == pytest.approx(1.0)


def test_zoom_tools_share_the_lap_row_when_a_translated_option_is_wide(scene, qapp):
    track, _profile, dock, bus, loader = scene
    dock.show()
    deliver(bus, loader, [make_lap(track, name) for name in ("a.csv", "b.csv")])
    combo = dock._colour_combo
    # Exercise a long translation on every platform, regardless of the active language.
    metrics = combo.fontMetrics()
    text = "M" * (185 // metrics.horizontalAdvance("M"))
    combo.setItemText(combo.currentIndex(), text)
    dock.resize(360, 500)
    qapp.processEvents()
    assert dock._lap_row.indexOf(dock._zoom_tools) >= 0
    assert combo.width() >= metrics.horizontalAdvance(text) + 24
    assert dock._lap_combo.geometry().right() < dock._zoom_tools.x()
    assert dock._lap_combo.accessibleName() == tr("Recorded lap")
    dock.resize(780, 500)
    qapp.processEvents()
    assert dock._tool_row.indexOf(dock._zoom_tools) >= 0
    assert dock._lap_label.isVisible()


def test_wheel_zoom_stays_under_the_pointer_and_drag_moves_the_map(scene, qapp):
    track, _profile, dock, bus, loader = scene
    dock.show()
    deliver(bus, loader, [make_lap(track)])
    plot = dock._plot
    viewport = plot.viewport()
    box = plot.getViewBox()
    point = viewport.rect().center() + QPoint(100, 50)

    def world_at(pos):
        return box.mapSceneToView(plot.mapToScene(pos)).toTuple()

    def wheel(delta):
        event = QWheelEvent(
            QPointF(point),
            QPointF(viewport.mapToGlobal(point)),
            QPoint(),
            QPoint(0, delta),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.ScrollUpdate,
            False,
        )
        qapp.sendEvent(viewport, event)
        qapp.processEvents()

    fitted, anchor = _view(dock), world_at(point)
    wheel(120)
    assert _view(dock).width() < fitted.width()
    assert world_at(point) == pytest.approx(anchor)
    end = point - QPoint(40, 30)
    QTest.mousePress(viewport, Qt.MouseButton.LeftButton, pos=point)
    QTest.mouseMove(viewport, end)
    QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, pos=end)
    qapp.processEvents()
    assert world_at(end) == pytest.approx(anchor)
    wheel(-240)
    assert _view(dock) == fitted
    assert all(box.autoRangeEnabled())


def test_a_double_click_fits_the_track_again(scene, qapp):
    track, _lfs, dock, bus, loader = scene
    dock.show()
    deliver(bus, loader, [make_lap(track)])
    qapp.processEvents()
    fitted = _view(dock)
    dock._plot.getViewBox().setRange(xRange=(10.0, 30.0), yRange=(40.0, 60.0), padding=0)
    assert _view(dock).width() < 0.2 * fitted.width()
    accepted = []
    dock._on_map_clicked(SimpleNamespace(double=lambda: False, accept=lambda: accepted.append(1)))
    assert _view(dock).width() < 0.2 * fitted.width(), "a single click is not a reset"
    dock._on_map_clicked(SimpleNamespace(double=lambda: True, accept=lambda: accepted.append(1)))
    qapp.processEvents()
    assert accepted == [1]
    again = _view(dock)
    assert again.width() == pytest.approx(fitted.width(), rel=0.01)
    assert again.center().x() == pytest.approx(fitted.center().x(), abs=1.0)


def test_scale_bar_shows_a_round_length_that_fits(scene, qapp):
    track, _lfs, dock, bus, loader = scene
    dock.show()
    assert not dock._scale_bar.isVisible(), "nothing on the map: nothing to measure"
    deliver(bus, loader, [make_lap(track)])
    qapp.processEvents()
    bar = dock._scale_bar
    assert bar.isVisible()
    metres_per_pixel = dock._plot.getViewBox().viewPixelSize()[0]
    assert bar.length_m in (10.0, 20.0, 50.0, 100.0)
    assert 0.4 * bar.MAX_BAR_PX < bar.length_m / metres_per_pixel <= bar.MAX_BAR_PX
    assert bar.label() == f"{bar.length_m:g} m"
    # Zoomed in, the bar stands for less.
    before = bar.length_m
    dock._plot.getViewBox().setRange(xRange=(90.0, 110.0), yRange=(-10.0, 10.0), padding=0)
    qapp.processEvents()
    assert bar.length_m < before
    dock._plot.getViewBox().setRange(xRange=(-3000.0, 3000.0), yRange=(-3000.0, 3000.0), padding=0)
    qapp.processEvents()
    assert bar.label() == "1 km"


# ---------------------------------------------------------------------------
# Marks beside the track: corner numbers, finish line, sectors
# ---------------------------------------------------------------------------

STRAIGHT = 400.0
BEND = 50.0


@pytest.fixture
def stadium(qapp, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, tables):
    """Two straights and two left-hand hairpins; the finish line 100 m down the first straight."""
    profile = make_track_folders()
    track = make_track_from(
        profile / "smx", "ST1", stadium_xyz(STRAIGHT, BEND, 5.0), finish_node=20
    )
    tables["ST1"] = track.table_path
    bus, loader = SignalBus(), StubLoader()
    dock = TrackMapDock(loader, bus)
    dock.resize(900, 500)
    dock.show()
    yield track, profile, dock, bus, loader
    dispose(dock)


def _on_screen(dock: TrackMapDock, x: float, y: float) -> QPointF:
    """A point of the map in pixels of the plot."""
    return dock._plot.mapFromScene(dock._plot.getViewBox().mapViewToScene(QPointF(x, y)))


def _chip_on_screen(dock: TrackMapDock, label) -> QRectF:
    """The chip of a label in pixels of the plot."""
    return label.deviceTransform(dock._plot.viewportTransform()).mapRect(label.chip_rect())


def _labels(pool) -> list:
    return [label for label in pool if label.isVisible()]


def test_demo_numbers_fit_when_resizing_and_the_scale_keeps_clear(qapp):
    assets = Path(__file__).resolve().parents[2] / "assets"
    laps = [LapTelemetry.from_csv(assets / f"synthetic_BL1_FBM_lap0{i}.csv") for i in (1, 2)]
    bus, loader = SignalBus(), StubLoader()
    dock = TrackMapDock(loader, bus)
    dock.layer_action(LAYER_PICTURE).setChecked(False)
    dock.show()
    try:
        deliver(bus, loader, laps)
        box = dock._plot.getViewBox()
        for width, height in ((380, 365), (360, 680), (690, 360), (380, 460)):
            dock.resize(width, height)
            qapp.processEvents()
            qapp.processEvents()
            viewport = QRectF(dock._plot.viewport().rect())
            scale = dock._scale_bar
            assert scale.isVisible()
            transform = scale.deviceTransform(dock._plot.viewportTransform())
            taken = [transform.mapRect(scale.boundingRect())]
            numbers = _labels(dock._corner_labels)
            assert len(numbers) == 7
            for label in numbers:
                chip = _chip_on_screen(dock, label)
                assert viewport.contains(chip), (width, height, label.text)
                assert not any(chip.intersects(rect) for rect in taken), (width, height, label.text)
                taken.append(chip)
        # A manual zoom must survive the same changes to the dock's aspect.
        box.setRange(xRange=(0, 60), yRange=(-200, -140), padding=0)
        dock.resize(640, 380)
        qapp.processEvents()
        assert not any(box.autoRangeEnabled())
        assert _view(dock).center() == QPointF(30, -170)
        assert _view(dock).height() < 100
    finally:
        dispose(dock)


@pytest.mark.parametrize("with_pth", [True, False], ids=["road-from-pth", "laps-alone"])
def test_corner_numbers_stand_beside_the_track_on_the_outside_of_the_bend(
    stadium, qapp, with_pth, monkeypatch
):
    track, profile, dock, bus, loader = stadium
    if not with_pth:
        (profile / "smx" / "ST1.pth").unlink()
        monkeypatch.setattr(dock_module, "cached_track_geometry", lambda _track: None)
    lap = make_lap(track)
    deliver(bus, loader, [lap])
    qapp.processEvents()
    numbers = _labels(dock._corner_labels)
    assert [label.text for label in numbers] == ["1", "2"]
    assert dock.layer_problem(LAYER_CORNERS) == ""
    # The first hairpin is the one at the east end, the second at the west end:
    # both are left-handers, so their outside is away from the middle of the track.
    edge = HALF_WIDTH if with_pth else 0.0  # beside the road when its edges are known
    first, second = numbers
    assert (first.pos().x(), first.pos().y()) == pytest.approx(
        (STRAIGHT / 2 + BEND + edge, 0.0), abs=4.0
    )
    assert (second.pos().x(), second.pos().y()) == pytest.approx(
        (-STRAIGHT / 2 - BEND - edge, 0.0), abs=4.0
    )
    line_x, line_y = dock._lines[lap.source_path].getData()
    on_line = [_on_screen(dock, x, y) for x, y in zip(line_x, line_y, strict=True)]
    for label, outward in ((first, 1.0), (second, -1.0)):
        chip = _chip_on_screen(dock, label)
        anchor = _on_screen(dock, label.pos().x(), label.pos().y())
        # Pushed away from the track, to the side the bend bulges towards ...
        assert (chip.center().x() - anchor.x()) * outward > 8.0
        assert abs(chip.center().y() - anchor.y()) < 3.0
        # ... and never on top of the line.
        assert not any(chip.adjusted(-2, -2, 2, 2).contains(point) for point in on_line)
    dock.layer_action(LAYER_CORNERS).setChecked(False)
    assert _labels(dock._corner_labels) == []
    dock.layer_action(LAYER_CORNERS).setChecked(True)
    assert len(_labels(dock._corner_labels)) == 2


def test_timing_lines_stay_clear_of_laps_and_chips_with_or_without_a_picture(qapp):
    assets = Path(__file__).resolve().parents[2] / "assets"
    laps = [LapTelemetry.from_csv(assets / f"synthetic_BL1_FBM_lap0{i}.csv") for i in (1, 2)]
    bus, loader = SignalBus(), StubLoader()
    dock = TrackMapDock(loader, bus)
    dock.resize(400, 495)
    dock.show()
    try:
        deliver(bus, loader, laps)
        for enabled in (False, True):
            dock.layer_action(LAYER_PICTURE).setChecked(enabled)
            assert dock.wait_until_idle()
            qapp.processEvents()
            assert dock._picture_item.isVisible() == enabled
            bars = _labels(dock._mark_bars)
            assert [bar.pen().color().name() for bar in bars] == [
                MAP_FINISH_COLOR,
                *MAP_SECTOR_COLORS[:2],
            ]
            arrow = dock._direction_arrow
            assert arrow.isVisible() and arrow.pen().color().name() == MAP_FINISH_COLOR
            assert dock._direction_outline.path() == arrow.path()
            area = arrow.deviceTransform(dock._plot.viewportTransform()).mapRect(
                arrow.boundingRect()
            )
            for label in _labels(dock._corner_labels):
                assert not _chip_on_screen(dock, label).intersects(area)
            for bar in bars:
                transform = bar.deviceTransform(dock._plot.viewportTransform())
                stroke = transform.map(bar.line())
                assert stroke.length() >= 19.9
                area = QRectF(stroke.p1(), stroke.p2()).normalized().adjusted(-2, -2, 2, 2)
                for label in _labels(dock._corner_labels):
                    assert not _chip_on_screen(dock, label).intersects(area)
        # A close view still shows the physical span of the road.
        center = bars[0].line().center()
        dock._plot.getViewBox().setRange(
            rect=QRectF(center.x() - 50, center.y() - 50, 100, 100), padding=0
        )
        qapp.processEvents()
        assert bars[0].scale() == 1
    finally:
        dispose(dock)


def test_profile_splits_are_in_lap_order_and_give_way_to_captured_times(scene):
    track, _profile, dock, bus, loader = scene
    track.pth_path.write_bytes(
        build_pth(circle_xyz(RADIUS, 120), finish_node=30, split_nodes=(75, 15))
    )
    deliver(bus, loader, [make_lap(track)])
    bars = _labels(dock._mark_bars)
    assert len(bars) == 3
    for bar, index in zip(bars, (0, 45, 105), strict=True):
        middle = bar.line().center()
        assert (middle.x(), middle.y()) == pytest.approx(tuple(track.profile.pos[index, :2]))
    lap = make_lap(track, "timed.csv")
    lap.raw["ctx_view_last_split1_ms"] = 5_000.0
    deliver(bus, loader, [lap])
    bars = _labels(dock._mark_bars)
    assert len(bars) == 2
    middle = bars[1].line().center()
    assert (middle.x(), middle.y()) == pytest.approx(tuple(track.at(200.0)[0][:2]), abs=0.1)


def test_a_partial_trace_with_only_a_split_does_not_get_a_finish_arrow(scene):
    track, _profile, dock, bus, loader = scene
    dock.show()
    deliver(bus, loader, [make_lap(track)])
    assert dock._direction_arrow.isVisible()
    partial = make_lap(track, "partial.csv", start_m=50, length_m=400, track_name=None)
    partial.raw["ctx_view_last_split1_ms"] = 5_000.0
    deliver(bus, loader, [partial])
    assert [bar.pen().color().name() for bar in _labels(dock._mark_bars)] == [MAP_SECTOR_COLORS[0]]
    assert not dock._direction_arrow.isVisible() and not dock._direction_outline.isVisible()


def test_finish_line_is_a_white_bar_without_a_text_label(stadium, qapp):
    track, _profile, dock, bus, loader = stadium
    deliver(bus, loader, [make_lap(track)])
    qapp.processEvents()
    bars = [bar for bar in dock._mark_bars if bar.isVisible()]
    assert len(bars) == 1 and bars[0].pen().color().name() == "#ffffff"
    labels = [item for item in dock._plot.scene().items() if isinstance(item, dock_module.MapLabel)]
    assert set(labels) == set(dock._corner_labels)
    # The line is 100 m down the lower straight (which runs east at y = -50).
    here = track.at(0.0)[0]
    assert (here[0], here[1]) == pytest.approx((-STRAIGHT / 2 + 100.0, -BEND), abs=0.5)
    line = bars[0].line()
    assert line.x1() == pytest.approx(here[0], abs=0.5) and line.x2() == pytest.approx(
        here[0], abs=0.5
    )
    # From edge to edge and a little beyond, so that it shows either side of the laps.
    assert sorted((line.y1(), line.y2())) == pytest.approx(
        [-BEND - HALF_WIDTH - 4.0, -BEND + HALF_WIDTH + 4.0], abs=0.5
    )
    dock.layer_action(LAYER_SECTORS).setChecked(False)
    assert not bars[0].isVisible()
    assert not dock._direction_arrow.isVisible() and not dock._direction_outline.isVisible()
    dock.layer_action(LAYER_SECTORS).setChecked(True)
    assert dock._direction_arrow.isVisible() and dock._direction_outline.isVisible()
    assert _labels(dock._corner_labels)


def test_sector_lines_are_where_the_laps_say_the_splits_are(stadium, qapp):
    """The capture holds split times; the lap says how far the car was then."""
    track, _profile, dock, bus, loader = stadium
    lap = make_lap(track)  # 40 m/s from the line
    lap.raw["ctx_view_last_split1_ms"] = 5_000.0
    lap.raw["ctx_view_last_split2_ms"] = 14_000.0
    lap.raw["ctx_view_last_split3_ms"] = 20_000.0
    deliver(bus, loader, [lap])
    qapp.processEvents()
    bars = [bar for bar in dock._mark_bars if bar.isVisible()]
    assert [bar.pen().color().name() for bar in bars] == [MAP_FINISH_COLOR, *MAP_SECTOR_COLORS]
    dock.layer_action(LAYER_CORNERS).setChecked(False)
    assert not any(
        item.isVisible()
        for item in dock._plot.scene().items()
        if isinstance(item, dock_module.MapLabel)
    )
    for bar, position in zip(bars[1:], (200.0, 560.0, 800.0), strict=True):
        assert bar.isVisible()
        middle = bar.line().center()
        here = track.at(position)[0]
        assert (middle.x(), middle.y()) == pytest.approx((here[0], here[1]), abs=1.5)
    assert dock.stats["marks"] == 1
    # Moving the cursor, or the same lap delivered again, places nothing anew.
    bus.cursor_moved.emit(50.0)
    loader.lap_loaded.emit(lap.source_path, lap)
    assert dock.stats["marks"] == 1


# ---------------------------------------------------------------------------
# Translations
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("module", ["track_map_dock", "track_elevation_dock"])
def test_every_text_the_docks_translate_has_a_spanish_entry(module):
    source = (Path(widgets.__file__).parent / f"{module}.py").read_text(encoding="utf-8")
    texts = [
        node.args[0].value
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "tr"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str)
    ]
    assert texts, "the dock is expected to translate its texts"
    missing = sorted({text for text in texts if text not in _ES})
    assert not missing, f"no Spanish entry for: {missing}"
