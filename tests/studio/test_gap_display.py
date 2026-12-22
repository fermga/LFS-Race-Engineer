"""Readable, directional gaps, including partial timing data on the grid."""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.theme import OVERLAY_TEXT
from lfs_telemetry.studio.widgets._format import NO_VALUE
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules.gaps import GapAheadWindow, GapBehindWindow
from tests.studio._live_fixtures import dispose, real_snapshot


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
def test_direction_markers_point_opposite_ways_and_large_gaps_fit(qapp, scale, monkeypatch):
    def marker_widths(cls):
        source = LiveDataSource()
        direction = cls.DIRECTION
        traffic = {
            f"{direction}_pos": 32,
            f"{direction}_gap_s": 12345,
            f"{direction}_gap_m": 11300,
        }
        source.feed(real_snapshot(traffic=traffic))
        win = cls(source)
        draws = {}
        draw = win._draw_text

        def observe(p, rect, flags, text, font, colour):
            draws[text] = rect
            draw(p, rect, flags, text, font, colour)

        monkeypatch.setattr(win, "_draw_text", observe)
        try:
            win.resize(*(round(n * scale) for n in win._default_size))
            image = win.render_to_image()
            assert draws[tr(cls.LABEL)].center().y() == draws["P32"].center().y()
            assert 0 < draws["12345"].left() < draws["s"].right() < draws["11.3"].left()
            assert draws["km"].right() <= win.width()

            # At the left edge of the heading the only bright mark is
            # the triangle. Its broad end is opposite the direction of travel.
            widths = [
                sum(image.pixel(x, y) == OVERLAY_TEXT.rgb() for x in range(image.width() // 7))
                for y in range(image.height() // 3)
            ]
            return [width for width in widths if width]
        finally:
            dispose(win)

    up = marker_widths(GapAheadWindow)
    down = marker_widths(GapBehindWindow)
    assert up[0] < up[-1]
    assert down[0] > down[-1]


def test_wide_system_font_keeps_units_inside_each_half(qapp, monkeypatch):
    source = LiveDataSource()
    source.feed(real_snapshot(traffic={"ahead_gap_s": 12345, "ahead_gap_m": 11300}))
    win = GapAheadWindow(source)
    draws = {}
    original_font = win._font

    def wide_font(*args, **kwargs):
        font = original_font(*args, **kwargs)
        font.setStretch(150)
        return font

    def observe(p, rect, flags, text, font, colour):
        draws[text] = rect

    monkeypatch.setattr(win, "_font", wide_font)
    monkeypatch.setattr(win, "_draw_text", observe)
    try:
        win.resize(114, 50)
        win.render_to_image()
        split = win.width() * 0.55
        assert 0 < draws["12345"].left() < draws["s"].right() <= split
        assert split < draws["11.3"].left() < draws["km"].right() <= win.width()
    finally:
        dispose(win)


def test_distance_survives_without_time_and_unknown_values_have_no_units(qapp, monkeypatch):
    source = LiveDataSource()
    win = GapAheadWindow(source)
    texts = []
    draw = win._draw_text

    def observe(p, rect, flags, text, font, colour):
        texts.append(text)
        draw(p, rect, flags, text, font, colour)

    monkeypatch.setattr(win, "_draw_text", observe)
    try:
        source.feed(real_snapshot(traffic={"ahead_pos": 2, "ahead_gap_m": 4}))
        win.render_to_image()
        assert set(texts) == {tr("AHEAD"), "P2", NO_VALUE, "4", "m"}
        texts.clear()
        source.feed(real_snapshot(traffic={}))
        win.render_to_image()
        assert set(texts) == {tr("AHEAD"), NO_VALUE}
    finally:
        dispose(win)
