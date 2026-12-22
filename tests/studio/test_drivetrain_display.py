"""Speed, gear and fuel on the shared desktop and VR paint path."""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio import theme
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import (
    FuelLapsRemainingWindow,
    FuelPctWindow,
    GearWindow,
    SpeedWindow,
)
from tests.studio._live_fixtures import dispose, real_snapshot


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
def test_drive_readouts_keep_their_roles_and_positions(qapp, scale, monkeypatch):
    source = LiveDataSource()
    speed, gear, fuel = SpeedWindow(source), GearWindow(source), FuelLapsRemainingWindow(source)
    seen = {}

    def observe(p, rect, flags, text, font, colour):
        seen[text] = (rect, colour)

    try:
        for win in (speed, gear, fuel):
            win.resize(*(round(d * scale) for d in win._default_size))
            monkeypatch.setattr(win, "_draw_text", observe)
        unit = None
        for raw, label, colour, kmh in (
            (2, "1", theme.OVERLAY_TEXT, 108),
            (1, "N", theme.OVERLAY_DRIVER, 99),
            (0, "R", theme.OVERLAY_CAUTION, 3),
        ):
            seen.clear()
            source.feed(real_snapshot(view_speed_kmh=kmh, view_gear=raw))
            gear.render_to_image()
            speed.render_to_image()
            assert seen[label][1] == colour
            assert seen[str(kmh)][0].right() < seen["km/h"][0].left()
            if unit is not None:
                assert seen["km/h"][0] == unit
            unit = seen["km/h"][0]

        source.feed(real_snapshot(fuel_laps_remaining=18.0, fuel_margin_laps=-0.02))
        fuel.render_to_image()
        assert seen[tr("RANGE (LAPS)")][0].right() < seen[tr("AT FINISH")][0].left()
        assert seen["18.0"][1] == theme.OVERLAY_TEXT
        assert seen["−0.02"][1] == theme.OVERLAY_BAD
        assert seen["18.0"][0].right() < seen["−0.02"][0].left()
        seen.clear()
        source.feed(real_snapshot(fuel_laps_remaining=18.0))
        fuel.render_to_image()
        assert tr("AT FINISH") not in seen and "18.0" in seen
    finally:
        dispose(speed, gear, fuel)


def test_fuel_gauge_follows_the_readout_and_hides_without_data(qapp):
    source = LiveDataSource()
    win = FuelPctWindow(source)

    def render(pct):
        source.feed(real_snapshot(view_fuel_pct=pct))
        return win.render_to_image()

    try:
        half, full, missing = render(50.0), render(100.0), render(None)
        y = int(half.height() * 0.89)
        for x in (int(half.width() * 0.3), int(half.width() * 0.7)):
            assert full.pixelColor(x, y) == theme.OVERLAY_DRIVER
            assert (half.pixelColor(x, y) == theme.OVERLAY_DRIVER) == (x < half.width() / 2)
            assert missing.pixelColor(x, y) != theme.OVERLAY_DRIVER
    finally:
        dispose(win)
