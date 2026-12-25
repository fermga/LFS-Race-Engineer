"""The circuit map can be previewed, configured and switched on independently."""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QAbstractButton, QAbstractSpinBox, QComboBox, QSlider

from lfs_telemetry.app.capture_runner import CaptureRunner
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets.live_modules import TrackMapWindow
from lfs_telemetry.studio.widgets.live_modules._layout import first_geometry
from lfs_telemetry.studio.widgets.live_tab import LiveTab
from tests.studio._live_fixtures import dispose, show


@pytest.fixture()
def make_tab():
    app = create_app([sys.argv[0]])
    tabs: list[LiveTab] = []

    def build() -> LiveTab:
        tab = show(LiveTab(CaptureRunner(), SignalBus()))
        tabs.append(tab)
        tab._buttons["track_map"].click()
        app.processEvents()
        return tab

    yield build
    dispose(*tabs)


def _settings_of_the_map(tab) -> list:
    """Every control the user can touch in the box of the map layer."""
    box = tab._specific["track_map"]
    kinds = (QAbstractButton, QAbstractSpinBox, QComboBox, QSlider)
    return [control for kind in kinds for control in box.findChildren(kind)]


def test_map_preview_has_a_legend_without_rank_controls_or_a_capture(make_tab):
    tab = make_tab()
    assert tab._title.text() == tr("Track map")
    assert tab._map_legend.isVisible() and not tab._legend.isVisible()
    # The arrows say it all: the one choice of the map is its theoretical line.
    assert _settings_of_the_map(tab) == [tab._map_line]
    assert not tab._map_line.isChecked()
    assert not tab._checkboxes["track_map"].isChecked()
    assert not tab._preview._image.isNull()
    assert tab._widgets["track_map"] is None and not tab._source.has_viewers
    tab._buttons["track_traffic"].click()
    assert not tab._map_legend.isVisible()


def test_map_avoids_an_existing_gap_only_on_first_activation(make_tab):
    tab = make_tab()
    tab._checkboxes["gap_ahead"].click()
    gap = tab._widgets["gap_ahead"]
    screen = gap.screen().availableGeometry()
    initial = first_geometry("track_map", (244, 228), screen)
    gap.move(initial.topLeft())
    original = gap.geometry()
    tab._checkboxes["track_map"].click()
    panel = tab._widgets["track_map"]
    assert not panel.geometry().intersects(original)
    assert gap.geometry() == original
    # An intentional overlap is the user's choice and survives a restart.
    panel.move(original.topLeft())
    tab.shutdown()
    again = make_tab()
    assert again._widgets["track_map"].pos() == original.topLeft()
    assert again._widgets["gap_ahead"].geometry() == original


def test_map_activation_survives_restart(make_tab):
    tab = make_tab()
    tab._checkboxes["track_map"].click()
    window = tab._widgets["track_map"]
    assert isinstance(window, TrackMapWindow) and window.isVisible()
    tab.shutdown()
    again = make_tab()
    restored = again._widgets["track_map"]
    assert isinstance(restored, TrackMapWindow) and restored.isVisible()
    assert _settings_of_the_map(again) == [again._map_line]
