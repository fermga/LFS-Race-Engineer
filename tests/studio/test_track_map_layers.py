"""What the track-map dock draws for a lap, and what it says when it cannot.

Synthetic tracks (a ring, a stadium) with their PTH, racing-line table and
KNW files in a temporary folder that passes for an LFS install: no real
LFS, no capture.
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

from PySide6.QtCore import QPointF, QRectF  # noqa: E402

from lfs_telemetry import lfs_paths  # noqa: E402
from lfs_telemetry.studio import widgets  # noqa: E402
from lfs_telemetry.studio.app import create_app  # noqa: E402
from lfs_telemetry.studio.i18n import _ES, tr  # noqa: E402
from lfs_telemetry.studio.signals import SignalBus  # noqa: E402
from lfs_telemetry.studio.theme import CURSOR_COLOR  # noqa: E402
from lfs_telemetry.studio.widgets import track_map_dock as dock_module  # noqa: E402
from lfs_telemetry.studio.widgets.track_map_dock import (  # noqa: E402
    LAYER_AI,
    LAYER_CORNERS,
    LAYER_EDGES,
    LAYER_PICTURE,
    LAYER_REFERENCE,
    LAYER_SECTORS,
    TrackMapDock,
)
from lfs_telemetry.telemetry import corners as corners_module  # noqa: E402
from lfs_telemetry.telemetry.track.loader import load_track_geometry  # noqa: E402
from tests.studio._dock_fixtures import (  # noqa: E402
    StubLoader,
    deliver,
    make_fake_lfs,
    make_lap,
    make_track,
    make_track_from,
    no_lfs_on_this_machine,
    write_knw,
)
from tests.studio._workbook_fixtures import dispose  # noqa: E402
from tests.track_builders import stadium_xyz  # noqa: E402

RADIUS = 100.0
LAP = 2.0 * math.pi * RADIUS
HALF_WIDTH = 5.0

ALL_LAYERS = (LAYER_PICTURE, LAYER_EDGES, LAYER_CORNERS, LAYER_SECTORS, LAYER_REFERENCE, LAYER_AI)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def tables(monkeypatch: pytest.MonkeyPatch) -> dict[str, Path]:
    """The racing-line tables the application "ships": filled in by each scene."""
    known: dict[str, Path] = {}
    monkeypatch.setattr(dock_module, "find_racing_line_csv", lambda name: known.get(name.upper()))
    monkeypatch.setattr(
        corners_module,
        "cached_track_geometry",
        lambda name: load_track_geometry(name, path=known[name]) if name in known else None,
    )
    return known


@pytest.fixture
def scene(qapp, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, tables):
    """A fake LFS folder holding ``XX1.pth``; the dock knows no other LFS."""
    no_lfs_on_this_machine(monkeypatch)
    lfs = make_fake_lfs(tmp_path / "Games" / "LFS")
    track = make_track(lfs / "data" / "smx", "XX1", radius=RADIUS, n_nodes=120, finish_node=30)
    # The racing-line table ships with the application, not with LFS.
    tables["XX1"] = track.table_path
    bus, loader = SignalBus(), StubLoader()
    dock = TrackMapDock(loader, bus)
    dock.resize(600, 600)
    yield track, lfs, dock, bus, loader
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
# The AI line (KNW)
# ---------------------------------------------------------------------------


def test_ai_line_is_drawn_for_the_car_and_track_of_the_lap(scene):
    """From selecting the lap to the line on the map, with the configured LFS folder."""
    track, lfs, dock, bus, loader = scene
    lfs_paths.set_lfs_dir(lfs)
    knw = write_knw(track, "XFG", lateral=2.0)
    knw.replace(lfs / "data" / "knw" / knw.name)
    deliver(bus, loader, [make_lap(track, car="XFG")])
    # The layer starts unticked: the line is known, and shown once it is asked for.
    assert dock._knw_item is None
    assert dock.layer_action(LAYER_AI).isEnabled() and dock.layer_problem(LAYER_AI) == ""
    dock.layer_action(LAYER_AI).setChecked(True)
    assert dock._knw_item is not None
    x, y = dock._knw_item.getData()
    # 2 m to the right of an anticlockwise circle is 2 m outside it.
    np.testing.assert_allclose(np.hypot(x, y), RADIUS + 2.0, atol=0.05)
    assert dock.stats["ai_line"] == 1
    dock.layer_action(LAYER_AI).setChecked(False)
    assert dock._knw_item is None and dock.stats["ai_line"] == 1


def test_layer_says_which_file_is_missing_and_where(scene):
    """A mod has no AI knowledge file: say so instead of drawing nothing in silence."""
    track, lfs, dock, bus, loader = scene
    lfs_paths.set_lfs_dir(lfs)
    dock.layer_action(LAYER_AI).setChecked(True)
    deliver(bus, loader, [make_lap(track, car="DBF12E")])
    assert dock._knw_item is None
    expected = tr("AI line not drawn: there is no {file} in {folder}.").format(
        file="XX1_DBF12E.knw", folder=lfs / "data" / "knw"
    )
    assert _greyed_with(dock, LAYER_AI, expected)
    # The road itself is there: its file is.
    assert dock.layer_action(LAYER_EDGES).isEnabled()


def test_layers_say_no_lfs_folder_is_set(scene):
    track, _lfs, dock, bus, loader = scene
    deliver(bus, loader, [make_lap(track)])
    assert dock._knw_item is None
    assert _greyed_with(
        dock, LAYER_AI, tr("AI line not drawn: no LFS folder is set (Tools → Configure LFS…).")
    )
    assert _greyed_with(
        dock,
        LAYER_EDGES,
        tr("Track edges not drawn: no LFS folder is set (Tools → Configure LFS…)."),
    )
    assert not dock._outline.isVisible()


def test_lfs_folder_set_later_is_used_without_a_restart(scene):
    """A missing file is not remembered for the rest of the session."""
    track, lfs, dock, bus, loader = scene
    dock.layer_action(LAYER_AI).setChecked(True)
    lap = make_lap(track, car="XFG")
    deliver(bus, loader, [lap])
    assert dock._knw_item is None and not dock._outline.isVisible()
    knw = write_knw(track, "XFG")
    knw.replace(lfs / "data" / "knw" / knw.name)
    lfs_paths.set_lfs_dir(lfs)
    deliver(bus, loader, [lap])  # the user selects the lap again
    assert dock._knw_item is not None
    assert dock.layer_problem(LAYER_AI) == "" and dock.layer_action(LAYER_AI).isEnabled()
    assert dock._outline.isVisible() and dock.layer_problem(LAYER_EDGES) == ""


def test_knw_of_another_track_is_reported_in_the_layer_and_the_log(scene, caplog):
    track, lfs, dock, bus, loader = scene
    lfs_paths.set_lfs_dir(lfs)
    from tests.track_builders import build_knw

    segments = [(0, 0, 100, 0.0, 1.0), (0, 100, 0, 0.0, 0.0)]
    (lfs / "data" / "knw" / "XX1_XFG.knw").write_bytes(build_knw(pth_nodes=200, segments=segments))
    with caplog.at_level("WARNING"):
        deliver(bus, loader, [make_lap(track, car="XFG")])
    assert dock._knw_item is None
    assert "do not belong together" in dock.layer_problem(LAYER_AI)
    assert not dock.layer_action(LAYER_AI).isEnabled()
    assert any("do not belong together" in r.getMessage() for r in caplog.records)


def test_no_lap_nothing_is_greyed_and_nothing_to_explain(scene):
    _track, _lfs, dock, bus, _loader = scene
    bus.laps_selected.emit([])
    assert dock._knw_item is None
    for layer in ALL_LAYERS:
        action = dock.layer_action(layer)
        assert dock.layer_problem(layer) == "" and action.isEnabled()
        # Qt gives an action without a tooltip its own text as one.
        assert action.toolTip() in ("", action.text())


def test_a_lap_that_does_not_say_its_track_greys_what_belongs_to_a_track(scene):
    track, lfs, dock, bus, loader = scene
    lfs_paths.set_lfs_dir(lfs)
    deliver(bus, loader, [make_lap(track, "nameless.csv", track_name=None)])
    assert len(dock._lines) == 1
    reason = tr("The capture does not say which track it is.")
    for layer in (LAYER_PICTURE, LAYER_EDGES, LAYER_REFERENCE, LAYER_AI):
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


def test_lap_without_any_distance_is_still_drawn(scene):
    """A basic OutSim capture: no place on the distance axis, but a path."""
    track, _lfs, dock, bus, loader = scene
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


def test_reference_line_comes_from_the_bundled_table(scene):
    track, _lfs, dock, bus, loader = scene
    dock.layer_action(LAYER_REFERENCE).setChecked(True)
    deliver(bus, loader, [make_lap(track)])
    assert dock._rline_item is not None
    x, _y = dock._rline_item.getData()
    assert x.size == track.profile.s.size
    assert dock.layer_problem(LAYER_REFERENCE) == ""
    # A track the application has no table for: no line, and the menu says why.
    deliver(bus, loader, [make_lap(track, "other.csv", track_name="ZZ9")])
    assert dock._rline_item is None
    assert _greyed_with(
        dock,
        LAYER_REFERENCE,
        tr("Reference line not drawn: the application has no table for {track}.").format(
            track="ZZ9"
        ),
    )


def test_road_edges_come_from_the_pth_file_of_lfs(scene):
    """Two thin lines either side of the laps, 5 m from the middle of this road."""
    track, lfs, dock, bus, loader = scene
    lfs_paths.set_lfs_dir(lfs)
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
    track, lfs, dock, bus, loader = scene
    lfs_paths.set_lfs_dir(lfs)
    deliver(bus, loader, [make_lap(track, "elsewhere.csv", track_name="ZZ9")])
    assert not dock._outline.isVisible()
    assert _greyed_with(
        dock,
        LAYER_EDGES,
        tr("Track edges not drawn: there is no {file} in {folder}.").format(
            file="ZZ9.pth", folder=lfs / "data" / "smx"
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
    track, lfs, dock, bus, loader = scene
    lfs_paths.set_lfs_dir(lfs)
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


def test_the_track_sets_the_zoom_not_the_picture_under_it(scene, qapp):
    """Blackwood's picture is 2.5 km wide; the laps on it here are a ring of 200 m."""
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
    no_lfs_on_this_machine(monkeypatch)
    lfs = make_fake_lfs(tmp_path / "LFS")
    track = make_track_from(
        lfs / "data" / "smx", "ST1", stadium_xyz(STRAIGHT, BEND, 5.0), finish_node=20
    )
    tables["ST1"] = track.table_path
    bus, loader = SignalBus(), StubLoader()
    dock = TrackMapDock(loader, bus)
    dock.resize(900, 500)
    dock.show()
    yield track, lfs, dock, bus, loader
    dispose(dock)


def _on_screen(dock: TrackMapDock, x: float, y: float) -> QPointF:
    """A point of the map in pixels of the plot."""
    return dock._plot.mapFromScene(dock._plot.getViewBox().mapViewToScene(QPointF(x, y)))


def _chip_on_screen(dock: TrackMapDock, label) -> QRectF:
    """The chip of a label in pixels of the plot."""
    return label.deviceTransform(dock._plot.viewportTransform()).mapRect(label.chip_rect())


def _labels(pool) -> list:
    return [label for label in pool if label.isVisible()]


@pytest.mark.parametrize("with_lfs", [True, False], ids=["road-from-pth", "laps-alone"])
def test_corner_numbers_stand_beside_the_track_on_the_outside_of_the_bend(stadium, qapp, with_lfs):
    track, lfs, dock, bus, loader = stadium
    if with_lfs:
        lfs_paths.set_lfs_dir(lfs)
    lap = make_lap(track)
    deliver(bus, loader, [lap])
    qapp.processEvents()
    numbers = _labels(dock._corner_labels)
    assert [label.text for label in numbers] == ["1", "2"]
    assert dock.layer_problem(LAYER_CORNERS) == ""
    # The first hairpin is the one at the east end, the second at the west end:
    # both are left-handers, so their outside is away from the middle of the track.
    edge = HALF_WIDTH if with_lfs else 0.0  # beside the road when its edges are known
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


def test_finish_line_is_a_bar_across_the_road_with_its_name_beside_it(stadium, qapp):
    track, lfs, dock, bus, loader = stadium
    lfs_paths.set_lfs_dir(lfs)
    deliver(bus, loader, [make_lap(track)])
    qapp.processEvents()
    bars = [bar for bar in dock._mark_bars if bar.isVisible()]
    names = _labels(dock._mark_labels)
    assert len(bars) == 1 and [label.text for label in names] == [tr("Finish")]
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
    # Its name is at the end that looks away from the middle of the circuit.
    name = names[0]
    assert name.pos().y() == pytest.approx(-BEND - HALF_WIDTH - 4.0, abs=0.5)
    chip = _chip_on_screen(dock, name)
    assert chip.top() > _on_screen(dock, here[0], name.pos().y()).y(), "below the bar on screen"
    dock.layer_action(LAYER_SECTORS).setChecked(False)
    assert not bars[0].isVisible() and _labels(dock._mark_labels) == []


def test_sector_lines_are_where_the_laps_say_the_splits_are(stadium, qapp):
    """The capture holds split times; the lap says how far the car was then."""
    track, lfs, dock, bus, loader = stadium
    lfs_paths.set_lfs_dir(lfs)
    lap = make_lap(track)  # 40 m/s from the line
    lap.raw["ctx_view_last_split1_ms"] = 5_000.0
    lap.raw["ctx_view_last_split2_ms"] = 14_000.0
    deliver(bus, loader, [lap])
    qapp.processEvents()
    names = [label.text for label in _labels(dock._mark_labels)]
    assert names == [tr("Finish"), "S1", "S2"]
    bars = [bar for bar in dock._mark_bars if bar.isVisible()]
    for bar, position in zip(bars[1:], (200.0, 560.0), strict=True):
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
