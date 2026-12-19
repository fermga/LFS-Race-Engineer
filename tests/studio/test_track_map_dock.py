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

import pytest

PySide6 = pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from lfs_telemetry.studio.app import create_app  # noqa: E402
from lfs_telemetry.studio.i18n import tr  # noqa: E402
from lfs_telemetry.studio.signals import SignalBus  # noqa: E402
from lfs_telemetry.studio.widgets.track_map_dock import (  # noqa: E402
    LAYER_AI,
    LAYER_CORNERS,
    LAYER_EDGES,
    LAYER_PICTURE,
    LAYER_REFERENCE,
    LAYER_SECTORS,
    TrackMapDock,
)
from lfs_telemetry.telemetry.track_map import PAINT_KINDS, PAINT_LAP, PAINT_SPEED  # noqa: E402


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


def _make_dock(qapp) -> TrackMapDock:
    return TrackMapDock(_StubLoader(), SignalBus())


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


def test_layers_are_check_boxes_of_a_menu_and_what_belongs_to_the_track_starts_on(qapp):
    """The picture, the edges, the corner numbers and the finish; not the two extra lines."""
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
                LAYER_AI,
            )
        }
        assert ticked == {
            LAYER_PICTURE: True,
            LAYER_EDGES: True,
            LAYER_CORNERS: True,
            LAYER_SECTORS: True,
            LAYER_REFERENCE: False,
            LAYER_AI: False,
        }
        texts = [action.text() for action in menu.actions() if action.isCheckable()]
        assert texts == [
            tr("Aerial picture"),
            tr("Track edges"),
            tr("Corner numbers"),
            tr("Finish line and sectors"),
            tr("Reference line"),
            tr("AI line"),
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
        dock.layer_action(LAYER_AI).setChecked(True)
        dock._overlay_slider.setValue(80)
        dock._on_colour_chosen(PAINT_KINDS.index(PAINT_SPEED))
    finally:
        dock.deleteLater()
    again = _make_dock(qapp)
    try:
        assert again.layer_action(LAYER_PICTURE).isChecked() is False
        assert again.layer_action(LAYER_AI).isChecked() is True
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
