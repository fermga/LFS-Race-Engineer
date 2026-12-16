"""What the track-map dock draws for a lap, and what it says when it cannot.

Synthetic ring track with its PTH, racing-line table and KNW files in a
temporary folder that passes for an LFS install: no real LFS, no capture.
"""

from __future__ import annotations

import ast
import math
import os
import sys
from pathlib import Path

import numpy as np
import pytest

PySide6 = pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from lfs_telemetry import lfs_paths  # noqa: E402
from lfs_telemetry.studio import widgets  # noqa: E402
from lfs_telemetry.studio.app import create_app  # noqa: E402
from lfs_telemetry.studio.i18n import _ES, tr  # noqa: E402
from lfs_telemetry.studio.signals import SignalBus  # noqa: E402
from lfs_telemetry.studio.theme import CURSOR_COLOR  # noqa: E402
from lfs_telemetry.studio.widgets import track_map_dock as dock_module  # noqa: E402
from lfs_telemetry.studio.widgets.track_map_dock import TrackMapDock  # noqa: E402
from tests.studio._dock_fixtures import (  # noqa: E402
    StubLoader,
    deliver,
    make_fake_lfs,
    make_lap,
    make_track,
    no_lfs_on_this_machine,
    write_knw,
)
from tests.studio._workbook_fixtures import dispose  # noqa: E402

RADIUS = 100.0
LAP = 2.0 * math.pi * RADIUS


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def scene(qapp, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A fake LFS folder holding ``XX1.pth``; the dock knows no other LFS."""
    no_lfs_on_this_machine(monkeypatch)
    lfs = make_fake_lfs(tmp_path / "Games" / "LFS")
    track = make_track(lfs / "data" / "smx", "XX1", radius=RADIUS, n_nodes=120, finish_node=30)
    # The racing-line table ships with the application, not with LFS.
    monkeypatch.setattr(
        dock_module,
        "find_racing_line_csv",
        lambda name: track.table_path if name.upper() == "XX1" else None,
    )
    bus, loader = SignalBus(), StubLoader()
    dock = TrackMapDock(loader, bus)
    dock.resize(600, 600)
    yield track, lfs, dock, bus, loader
    dispose(dock)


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
    assert dock._knw_item is not None, dock.legend_text()
    x, y = dock._knw_item.getData()
    # 2 m to the right of an anticlockwise circle is 2 m outside it.
    np.testing.assert_allclose(np.hypot(x, y), RADIUS + 2.0, atol=0.05)
    assert tr("AI line of {car}").format(car="XFG") in dock.legend_text()
    assert dock._knw_problem == ""


def test_legend_says_which_file_is_missing_and_where(scene):
    """A mod has no AI knowledge file: say so instead of drawing nothing in silence."""
    track, lfs, dock, bus, loader = scene
    lfs_paths.set_lfs_dir(lfs)
    deliver(bus, loader, [make_lap(track, car="DBF12E")])
    assert dock._knw_item is None
    expected = tr("AI line not drawn: there is no {file} in {folder}.").format(
        file="XX1_DBF12E.knw", folder=lfs / "data" / "knw"
    )
    assert expected in dock.legend_text()
    assert tr("AI line of {car}").format(car="DBF12E") not in dock.legend_text()


def test_legend_says_no_lfs_folder_is_set(scene):
    track, _lfs, dock, bus, loader = scene
    deliver(bus, loader, [make_lap(track)])
    assert dock._knw_item is None
    assert tr("AI line not drawn: no LFS folder is set (Tools → Configure LFS…).") in (
        dock.legend_text()
    )


def test_lfs_folder_set_later_is_used_without_a_restart(scene):
    """A missing file is not remembered for the rest of the session."""
    track, lfs, dock, bus, loader = scene
    lap = make_lap(track, car="XFG")
    deliver(bus, loader, [lap])
    assert dock._knw_item is None
    knw = write_knw(track, "XFG")
    knw.replace(lfs / "data" / "knw" / knw.name)
    lfs_paths.set_lfs_dir(lfs)
    deliver(bus, loader, [lap])  # the user selects the lap again
    assert dock._knw_item is not None
    assert dock._knw_problem == ""


def test_knw_of_another_track_is_reported_in_the_legend_and_the_log(scene, caplog):
    track, lfs, dock, bus, loader = scene
    lfs_paths.set_lfs_dir(lfs)
    from tests.track_builders import build_knw

    segments = [(0, 0, 100, 0.0, 1.0), (0, 100, 0, 0.0, 0.0)]
    (lfs / "data" / "knw" / "XX1_XFG.knw").write_bytes(build_knw(pth_nodes=200, segments=segments))
    with caplog.at_level("WARNING"):
        deliver(bus, loader, [make_lap(track, car="XFG")])
    assert dock._knw_item is None
    assert "do not belong together" in dock.legend_text()
    assert any("do not belong together" in r.getMessage() for r in caplog.records)


def test_no_lap_no_ai_line_and_nothing_to_explain(scene):
    _track, _lfs, dock, bus, _loader = scene
    bus.laps_selected.emit([])
    assert dock._knw_item is None and dock._knw_problem == ""
    assert "\n" not in dock.legend_text()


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


def test_broken_lap_does_not_stop_the_others(scene):
    track, _lfs, dock, bus, loader = scene
    good = make_lap(track, "good.csv")
    broken = make_lap(track, "broken.csv")
    broken.raw = broken.raw.drop(columns=["time_ms"])
    deliver(bus, loader, [broken, good])
    assert set(dock._lines) == {good.source_path}
    assert dock._anchor_path == good.source_path


def test_reference_line_and_its_slow_points_come_from_the_bundled_table(scene):
    track, _lfs, dock, bus, loader = scene
    deliver(bus, loader, [make_lap(track)])
    assert dock._rline_item is not None
    x, _y = dock._rline_item.getData()
    assert x.size == track.profile.s.size
    assert tr("reference line") in dock.legend_text()
    # A track the application has no table for: no line, nothing in the legend.
    deliver(bus, loader, [make_lap(track, "other.csv", track_name="ZZ9")])
    assert dock._rline_item is None
    assert tr("reference line") not in dock.legend_text()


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
    assert dock._overlay_problem == ""
    # An environment without a picture: nothing drawn, nothing to complain about.
    deliver(bus, loader, [make_lap(track, "la.csv", track_name="LA1")])
    assert dock._overlay_item is None and dock._overlay_problem == ""


def test_picture_that_cannot_be_decoded_is_reported(scene, tmp_path, monkeypatch, caplog):
    track, _lfs, dock, bus, loader = scene
    broken = tmp_path / "BL.png"
    broken.write_bytes(b"this is not a picture")
    monkeypatch.setattr(dock_module, "find_overlay_image", lambda env: broken)
    with caplog.at_level("WARNING"):
        deliver(bus, loader, [make_lap(track, track_name="BL1")])
        assert dock.wait_until_idle()
    assert dock._overlay_item is None
    assert tr("Track picture not shown: {file} could not be read.").format(file=broken) in (
        dock.legend_text()
    )
    assert any(str(broken) in r.getMessage() for r in caplog.records)
    assert len(dock._lines) == 1


def test_legend_shows_the_cursor_in_the_colour_it_is_drawn_in(scene):
    _track, _lfs, dock, _bus, _loader = scene
    assert f"color:{CURSOR_COLOR}" in dock._legend.text()
    assert tr("cursor") in dock.legend_text()
    assert dock._dot.colour == CURSOR_COLOR
    assert dock._dot.brush().color().name() == CURSOR_COLOR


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
