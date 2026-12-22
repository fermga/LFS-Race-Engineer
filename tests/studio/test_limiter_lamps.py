"""The limiter must blink without taking contrast away from the message."""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import PitLimiterWindow
from tests.studio._live_fixtures import real_snapshot


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
@pytest.mark.parametrize("speed", [79.7, 86.0])
def test_only_the_side_lamps_flash(qapp, scale, speed):
    source = LiveDataSource()
    win = PitLimiterWindow(source)
    try:
        win.resize(round(win.width() * scale), round(win.height() * scale))
        source.feed(real_snapshot(view_pit_limiter=True, view_speed_kmh=speed))
        win._clock = lambda: 0.0
        dark = win.render_to_image()
        win._clock = lambda: 0.5
        lit = win.render_to_image()
        w, h = lit.width(), lit.height()
        edge = w // 8
        for x in (0, w - edge):
            assert dark.copy(x, 0, edge, h // 2) != lit.copy(x, 0, edge, h // 2)
        assert dark.copy(edge, 0, w - 2 * edge, h) == lit.copy(edge, 0, w - 2 * edge, h)
        assert dark.copy(0, h // 2, w, h // 2) == lit.copy(0, h // 2, w, h // 2)
    finally:
        win.deleteLater()
