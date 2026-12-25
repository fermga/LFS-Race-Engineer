"""The map's transport stays legible when replaying several synthetic laps."""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtGui import QColor

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.theme import map_trace_color
from lfs_telemetry.studio.widgets.track_map_dock import TrackMapDock
from tests.studio._dock_fixtures import StubLoader, deliver, make_lap, make_track


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def replay(qapp, tmp_path):
    loader, bus = StubLoader(), SignalBus()
    dock = TrackMapDock(loader, bus)
    dock._clock = lambda: 25.0
    track = make_track(tmp_path, radius=520.0)
    laps = [make_lap(track, f"{i}.csv", speed_ms=v) for i, v in enumerate([40, 42, 38])]
    try:
        dock.resize(320, 340)
        dock.show()
        deliver(bus, loader, laps)
        yield dock, bus, laps
    finally:
        dock.shutdown()
        dock.close()
        dock.deleteLater()


def test_replay_clocks_keep_the_slider_in_place(replay, qapp):
    dock, bus, _laps = replay
    assert dock._replay_time(59.9998) == "01:00.000"
    duration = dock._duration_label.text()
    assert duration == dock._replay_time(dock._anchor_duration_s())
    slider = dock._scrub_slider
    geometry = slider.geometry()
    assert dock._time_label.geometry().right() < geometry.left()
    assert geometry.right() < dock._duration_label.x()
    for value in (140, 470, 650, 980):
        slider.setValue(value)
        qapp.processEvents()
        assert dock._time_label.text() == dock._replay_time(dock._playback_t_s)
        assert dock._duration_label.text() == duration
        assert slider.geometry() == geometry
    bus.laps_selected.emit([])
    assert dock._time_label.text() == dock._duration_label.text() == "00:00.000"
    assert not dock._btn_slow.isEnabled() and not dock._btn_fast.isEnabled()


def test_replay_markers_follow_the_view_and_release_the_cached_map(replay, qapp):
    dock, _bus, _laps = replay
    dock._btn_play.click()
    dock._scrub_slider.setValue(245)
    qapp.processEvents()
    box = dock._plot.getViewBox()
    assert box.childGroup.graphicsEffect() is not None
    assert dock._ghost_dots
    box.scaleBy((0.6, 0.6))
    qapp.processEvents()
    for dot in (dock._dot, *dock._ghost_dots.values()):
        assert dot.isVisible()
        assert dot.parentItem() is not box.childGroup
        assert dot.scenePos().toTuple() == pytest.approx(box.mapViewToScene(dot.pos()).toTuple())
    dock._on_stop()
    assert box.childGroup.graphicsEffect() is None


def test_replay_speed_buttons_follow_the_current_step(replay):
    dock, _bus, _laps = replay
    assert dock._btn_slow.x() < dock._speed_label.x() < dock._btn_fast.x()
    for _ in range(8):
        dock._btn_slow.click()
    assert dock._speed_label.text() == "0.25×"
    assert not dock._btn_slow.isEnabled() and dock._btn_fast.isEnabled()
    for _ in range(8):
        dock._btn_fast.click()
    assert dock._speed_label.text() == "8×"
    assert dock._btn_slow.isEnabled() and not dock._btn_fast.isEnabled()


def test_replay_ghosts_keep_lap_colours_and_contrast_with_their_own_lines(replay):
    dock, _bus, laps = replay
    dock._btn_play.click()
    assert dock._btn_play.accessibleName() == tr("Pause animation")
    for i, lap in enumerate(laps[1:], 1):
        ghost = dock._ghost_dots[lap.source_path]
        assert ghost.brush().color() == QColor(map_trace_color(i))
        assert ghost.pen().color() != ghost.brush().color()
        assert ghost.zValue() < dock._dot.zValue()
    dock._btn_play.click()
    assert dock._btn_play.accessibleName() == tr("Play animation along the lap")
    assert len(dock._ghost_dots) == 2
    dock._btn_stop.click()
    assert not dock._ghost_dots
