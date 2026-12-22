"""Both delta bars keep their scales and the opposite meanings of a gain."""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.theme import OVERLAY_BAD, OVERLAY_GOOD
from lfs_telemetry.studio.widgets._format import MINUS, NO_VALUE
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import DeltaBarWindow, SpeedDeltaBarWindow
from lfs_telemetry.studio.widgets.live_modules.session import build_session_view


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def test_close_laps_show_even_one_millisecond_and_reverse_without_lag(qapp):
    source = LiveDataSource()
    win = DeltaBarWindow(source, full_scale_ms=10_000)
    try:
        for ms, text, gain in (
            (24, "+0.024", False),
            (-1, MINUS + "0.001", True),
            (1, "+0.001", False),
            (0, "+0.000", None),
            (None, NO_VALUE, None),
        ):
            snap = {"delta_vs_best_ms": ms}
            source.feed(snap)
            image = win.render_to_image()
            assert win._build_view() == (text, gain, (ms or 0) / 10_000, False)
            session = build_session_view(snap)
            assert (session.delta, session.delta_gain) == (text, gain)
            centre = win._bar_rect().center()
            dpr = image.devicePixelRatio()
            for side, colour in ((-1, OVERLAY_GOOD), (1, OVERLAY_BAD)):
                x = round((centre.x() + side * 3) * dpr)
                fill = image.pixelColor(x, round(centre.y() * dpr))
                assert (fill == colour) == ((ms or 0) * side > 0)
    finally:
        win.deleteLater()


@pytest.mark.parametrize("scale", [0.6, 1, 2])
@pytest.mark.parametrize("sign", [-1, 1])
def test_half_scale_marks_and_fill_follow_the_configured_range(qapp, scale, sign, monkeypatch):
    source = LiveDataSource()
    source.feed({"delta_vs_best_ms": sign * 1800, "speed_delta_kmh_vs_best": sign * 22})
    for win, halfway, gain in (
        (DeltaBarWindow(source, full_scale_ms=1500), "0.75", sign < 0),
        (SpeedDeltaBarWindow(source, full_scale_kmh=18.5), "9.25", sign > 0),
    ):
        try:
            drawn = {}
            draw = win._draw_text

            def observe(p, rect, flags, text, font, colour, *, original=draw, seen=drawn):
                seen[text] = rect.center().x()
                original(p, rect, flags, text, font, colour)

            monkeypatch.setattr(win, "_draw_text", observe)
            win.resize(round(win.width() * scale), round(win.height() * scale))
            image = win.render_to_image()
            bar = win._bar_rect()
            assert drawn[MINUS + halfway] == pytest.approx(bar.left() + bar.width() / 4)
            assert drawn["+" + halfway] == pytest.approx(bar.right() - bar.width() / 4)
            dpr = image.devicePixelRatio()
            x = bar.center().x() + sign * bar.width() * 0.3
            fill = image.pixelColor(round(x * dpr), round(bar.center().y() * dpr))
            assert fill == (OVERLAY_GOOD if gain else OVERLAY_BAD)
        finally:
            win.deleteLater()
