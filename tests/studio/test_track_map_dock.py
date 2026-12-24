"""T2 — Smoke tests for :class:`TrackMapDock` covering construction,
layer toggling, and opacity slot wiring.

The deeper replay-transport tests live in ``test_track_replay.py``;
this file complements them with breadth across the dock's
non-playback controls so a regression in overlay/layer wiring is
caught even when no lap is loaded.
"""

from __future__ import annotations

import os
import sys
from dataclasses import replace

import numpy as np
import pytest

PySide6 = pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from lfs_telemetry.studio import theme  # noqa: E402
from lfs_telemetry.studio.app import create_app  # noqa: E402
from lfs_telemetry.studio.i18n import tr  # noqa: E402
from lfs_telemetry.studio.signals import SignalBus  # noqa: E402
from lfs_telemetry.studio.widgets import track_map_dock  # noqa: E402
from lfs_telemetry.studio.widgets.track_map_dock import (  # noqa: E402
    LAYER_CORNERS,
    LAYER_EDGES,
    LAYER_PICTURE,
    LAYER_REFERENCE,
    LAYER_SECTORS,
    TrackMapDock,
)
from lfs_telemetry.telemetry.map_style import MAP_STYLE  # noqa: E402
from lfs_telemetry.telemetry.track.loader import cached_track_geometry  # noqa: E402
from lfs_telemetry.telemetry.track_map import PAINT_KINDS, PAINT_LAP, PAINT_SPEED  # noqa: E402
from tests.studio._dock_fixtures import (  # noqa: E402
    StubLoader,
    deliver,
    make_lap,
    make_track,
    make_track_folders,
)
from tests.studio._workbook_fixtures import dispose  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def _make_dock(qapp) -> TrackMapDock:
    return TrackMapDock(StubLoader(), SignalBus())


def test_dock_constructs_empty(qapp):
    dock = _make_dock(qapp)
    try:
        assert dock._axis_kind == "distance"
        assert dock._loaded_laps == {}
        assert dock._anchor_trace is None
        assert 0.0 <= dock._overlay_opacity <= 1.0
        # A map has no axes in metres: a scale bar says how big things are.
        assert not dock._plot.getAxis("left").isVisible()
        assert not dock._plot.getAxis("bottom").isVisible()
        # Nothing to paint and nothing to choose from yet.
        assert dock._mode == PAINT_LAP and not dock._colour_combo.isEnabled()
        assert [dock._colour_combo.itemData(row) for row in range(dock._colour_combo.count())] == (
            list(PAINT_KINDS)
        )
        assert dock._lap_combo.isHidden()
    finally:
        dock.deleteLater()


def test_studio_and_observer_share_map_colours_and_default_picture_opacity(qapp):
    dock = _make_dock(qapp)
    try:
        assert dock._plot.backgroundBrush().color().name() == MAP_STYLE["background"]
        assert dock._overlay_opacity == MAP_STYLE["pictureOpacity"] == 0.35
        assert dock._overlay_slider.value() == 35
        assert MAP_STYLE["finish"] == theme.MAP_FINISH_COLOR
        assert MAP_STYLE["sector"] == theme.MAP_SECTOR_COLOR
        assert MAP_STYLE["labelText"] == theme.MAP_LABEL_TEXT_COLOR
        for key, colour in (
            ("edge", dock._outline.pen().color()),
            ("tarmac", dock._outline.brush().color()),
            ("labelBackground", theme.MAP_LABEL_BG_COLOR),
            ("labelBorder", theme.MAP_LABEL_BORDER_COLOR),
        ):
            r, g, b, alpha = colour.getRgb()
            assert MAP_STYLE[key] == f"rgba({r},{g},{b},{alpha / 255:.3f})"
    finally:
        dispose(dock)


def test_rockingham_layouts_use_both_signed_drive_limits_without_a_local_pth(qapp):
    dock = _make_dock(qapp)
    try:
        for track in (f"RO{i}" for i in range(1, 12)):
            geometry = cached_track_geometry(track)
            assert geometry is not None and geometry.drive_limits_m is not None
            dock._sync_outline(track)
            dock._sync_layers()
            assert dock._outline.isVisible() and not dock.layer_problem(LAYER_EDGES), track
            left, right = geometry.drive_limits_m.T
            normal = np.column_stack((np.sin(geometry.heading_rad), -np.cos(geometry.heading_rad)))
            expected = np.vstack(
                (geometry.xy + left[:, None] * normal, geometry.xy + right[:, None] * normal)
            )
            np.testing.assert_allclose(dock._outline_xy, expected)
            axis = dock._track_axis
            assert axis is not None and axis.lap_length_m == geometry.lap_length_m
            for node in (0, geometry.num_nodes // 2, geometry.num_nodes - 1):
                at = axis.at(geometry.s_m[node])
                assert (at.x_m, at.y_m) == pytest.approx(tuple(geometry.xy[node]))
                assert (at.left_m, at.right_m) == pytest.approx((-left[node], right[node]))
            assert axis.at(axis.lap_length_m) == axis.at(0)
    finally:
        dispose(dock)


def test_timing_lines_cross_the_actual_nodes_and_clear_on_untimed_paths(qapp):
    dock = _make_dock(qapp)
    try:
        dock.resize(450, 520)
        dock.show()
        for track, nodes in (
            ("AS5", (940, 93, 308, 641)),
            ("BL1", (364, 94, 254)),
            ("BL1R", (36, 145, 305)),
            ("AU3", (79, 57)),
            ("AU4", (79, 57)),
            ("BL4", ()),
            ("AU1", ()),
        ):
            geometry = cached_track_geometry(track)
            dock._sync_outline(track)
            assert dock._track_axis is not None
            dock._place_line_marks(dock._track_axis, [])
            dock._sync_layers()
            dock._plot.getViewBox().setRange(rect=dock._outline_bounds, padding=0.15)
            qapp.processEvents()
            dock._place_corner_panels()
            assert dock._direction_arrow.isVisible() == bool(nodes), track
            bars = [bar for bar in dock._mark_bars if bar.isVisible()]
            assert len(bars) == len(nodes), track
            if nodes:
                # The arrow points along the actual path, including on reverse layouts.
                arrow = dock._direction_arrow.path()
                tail, tip = arrow.elementAt(0), arrow.elementAt(1)
                direction = np.array([tip.x - tail.x, tail.y - tip.y])
                assert np.linalg.norm(direction) == pytest.approx(18)
                index = int(np.flatnonzero(geometry.pth_node == nodes[0])[0])
                forward = geometry.xy[min(index + 1, len(geometry.xy) - 1)] - geometry.xy[index - 1]
                assert direction @ forward > 17 * np.linalg.norm(forward), track
            for bar, node in zip(bars, nodes, strict=True):
                row = int(np.flatnonzero(geometry.pth_node == node)[0])
                point = geometry.xy[row]
                line = bar.line()
                # The node can be off-centre on a road with unequal drive limits.
                a = np.array([line.x1(), line.y1()])
                b = np.array([line.x2(), line.y2()])
                assert np.linalg.norm(point - a) + np.linalg.norm(point - b) == pytest.approx(
                    line.length()
                ), track
    finally:
        dispose(dock)


def test_track_edges_leave_lap_xy_untouched_and_a_local_pth_still_takes_priority(qapp, tmp_path):
    profile = make_track_folders()
    custom = make_track(tmp_path, "RO1", radius=100.0)
    lap = make_lap(custom)
    geometry = cached_track_geometry("RO1")
    xy = geometry.xy[: len(lap.raw)] + np.array([1.25, -0.75])
    lap.raw[["pos_x", "pos_y"]] = xy
    loader, bus = StubLoader(), SignalBus()
    dock = TrackMapDock(loader, bus)
    try:
        deliver(bus, loader, [lap])
        assert dock._outline.isVisible() and dock._track_axis.lap_length_m == geometry.lap_length_m
        np.testing.assert_array_equal(np.column_stack(dock._lines[lap.source_path].getData()), xy)
        (profile / "smx" / "RO1.pth").write_bytes(custom.pth_path.read_bytes())
        deliver(bus, loader, [lap])
        assert dock._track_axis.lap_length_m == pytest.approx(custom.lap_length_m)
        np.testing.assert_array_equal(np.column_stack(dock._lines[lap.source_path].getData()), xy)
    finally:
        dispose(dock)


def test_width_only_table_keeps_the_lap_visible_without_inventing_edges(
    qapp, tmp_path, monkeypatch
):
    legacy = replace(cached_track_geometry("RO1"), drive_limits_m=None)
    monkeypatch.setattr(track_map_dock, "cached_track_geometry", lambda _track: legacy)
    lap = make_lap(make_track(tmp_path, "RO1"))
    loader, bus = StubLoader(), SignalBus()
    dock = TrackMapDock(loader, bus)
    try:
        deliver(bus, loader, [lap])
        assert not dock._outline.isVisible() and not dock.layer_action(LAYER_EDGES).isEnabled()
        assert dock._track_axis is None and dock._mark_axis() is not None
        assert dock._lines[lap.source_path].isVisible()
    finally:
        dispose(dock)


def test_layers_are_check_boxes_of_a_menu_and_what_belongs_to_the_track_starts_on(qapp):
    """The theoretical line is the only layer that starts unticked."""
    dock = _make_dock(qapp)
    try:
        menu = dock._layers_button.menu()
        ticked = {
            name: dock.layer_action(name).isChecked()
            for name in (
                LAYER_PICTURE,
                LAYER_EDGES,
                LAYER_CORNERS,
                LAYER_SECTORS,
                LAYER_REFERENCE,
            )
        }
        assert ticked == {
            LAYER_PICTURE: True,
            LAYER_EDGES: True,
            LAYER_CORNERS: True,
            LAYER_SECTORS: True,
            LAYER_REFERENCE: False,
        }
        texts = [action.text() for action in menu.actions() if action.isCheckable()]
        assert texts == [
            tr("Aerial picture"),
            tr("Track edges"),
            tr("Corner numbers"),
            tr("Finish line and sectors"),
            tr("Theoretical line"),
        ]
        # With no lap there is nothing a layer could not be drawn for.
        assert all(dock.layer_action(name).isEnabled() for name in ticked)
        assert all(dock.layer_problem(name) == "" for name in ticked)
        assert tr("Calibrate map…") in [action.text() for action in menu.actions()]
    finally:
        dock.deleteLater()


def test_layers_opacity_and_colour_by_are_remembered(qapp):
    """What the user sets on the map is there the next time the window opens."""
    dock = _make_dock(qapp)
    try:
        dock.layer_action(LAYER_PICTURE).setChecked(False)
        dock.layer_action(LAYER_REFERENCE).setChecked(True)
        dock._overlay_slider.setValue(80)
        dock._on_colour_chosen(PAINT_KINDS.index(PAINT_SPEED))
    finally:
        dock.deleteLater()
    again = _make_dock(qapp)
    try:
        assert again.layer_action(LAYER_PICTURE).isChecked() is False
        assert again.layer_action(LAYER_REFERENCE).isChecked() is True
        assert again.layer_action(LAYER_EDGES).isChecked() is True
        assert again._overlay_opacity == pytest.approx(0.8)
        assert again._overlay_slider.value() == 80
        assert again._colour_choice == PAINT_SPEED
    finally:
        again.deleteLater()


def test_overlay_opacity_slot_clamps_and_stores(qapp):
    dock = _make_dock(qapp)
    try:
        dock._on_overlay_opacity(0)
        assert dock._overlay_opacity == pytest.approx(0.0)
        dock._on_overlay_opacity(100)
        assert dock._overlay_opacity == pytest.approx(1.0)
        dock._on_overlay_opacity(35)
        assert dock._overlay_opacity == pytest.approx(0.35)
        # Out-of-range values must still clamp to [0, 1].
        dock._on_overlay_opacity(-50)
        assert dock._overlay_opacity == pytest.approx(0.0)
        dock._on_overlay_opacity(250)
        assert dock._overlay_opacity == pytest.approx(1.0)
    finally:
        dock.deleteLater()


def test_dock_show_does_not_crash(qapp):
    dock = _make_dock(qapp)
    try:
        dock.resize(640, 480)
        dock.show()
        qapp.processEvents()
        dock.hide()
    finally:
        dock.deleteLater()


# ---------------------------------------------------------------------------
# The user's calibration file (ERR-55)
# ---------------------------------------------------------------------------


def _write_user_overlay_config(data: bytes):
    from lfs_telemetry.telemetry.track.overlay import user_overlay_config_path

    path = user_overlay_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def test_dock_builds_with_a_utf16_calibration_file_and_uses_it(qapp):
    """Saved from Notepad as "Unicode", the file used to stop the dock from being built."""
    import json

    path = _write_user_overlay_config(
        json.dumps({"BL": {"dx_m": 12.5, "dy_m": -4.0, "scale": 1.1}}).encode("utf-16")
    )
    before = path.read_bytes()
    dock = _make_dock(qapp)
    try:
        cal = dock._calibration_for("BL")
        assert (cal.dx_m, cal.dy_m, cal.scale) == (12.5, -4.0, 1.1)
        assert path.read_bytes() == before
    finally:
        dock.deleteLater()


@pytest.mark.parametrize(
    "content",
    [b"\xff\xfe\x00\xd8", b'{"BL": {"scale": ', b"[]", b'{"BL": {"scale": null, "dx_m": "x"}}'],
    ids=["undecodable", "truncated", "not-an-object", "bad-fields"],
)
def test_dock_builds_whatever_the_calibration_file_holds(qapp, caplog, content):
    from lfs_telemetry.telemetry.track.overlay import DEFAULT_CALIBRATION

    path = _write_user_overlay_config(content)
    with caplog.at_level("WARNING"):
        dock = _make_dock(qapp)
    try:
        # Nothing usable in the file: the bundled placement applies.
        assert dock._calibration_for("BL").scale == DEFAULT_CALIBRATION.scale
        assert path.read_bytes() == content, "the unreadable file must be left as it is"
        assert any("overlay c" in r.getMessage() for r in caplog.records)
    finally:
        dock.deleteLater()
