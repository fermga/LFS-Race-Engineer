"""Both delta bars keep their scales and the opposite meanings of a gain."""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.theme import OVERLAY_BAD, OVERLAY_GOOD
from lfs_telemetry.studio.widgets._format import MINUS
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import DeltaBarWindow, SpeedDeltaBarWindow


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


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
