"""The two race flags use independent, text-free halves of the overlay."""

from __future__ import annotations

import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtGui import QImage, QPainter

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.theme import OVERLAY_BLUE_FLAG, OVERLAY_CAUTION
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import FlagsWindow
from tests.studio._live_fixtures import dispose, real_snapshot


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
@pytest.mark.parametrize(
    ("blue", "yellow"), [(False, False), (True, False), (False, True), (True, True)]
)
def test_only_raised_flags_light_their_own_half_without_text(
    qapp, monkeypatch, scale, blue, yellow
):
    source = LiveDataSource()
    source.feed(real_snapshot(traffic={"blue_flag": blue, "yellow_flag": yellow}))
    win = FlagsWindow(source)
    texts = []
    draw_text = QPainter.drawText

    def observe(painter, *args, **kwargs):
        texts.extend(arg for arg in args if isinstance(arg, str) and arg.strip())
        return draw_text(painter, *args, **kwargs)

    try:
        win.resize(*(round(n * scale) for n in win._default_size))
        # Observe Qt's text calls regardless of language or font.
        with monkeypatch.context() as patch:
            patch.setattr(QPainter, "drawText", observe)
            image = win.render_to_image().convertToFormat(QImage.Format.Format_ARGB32)
        pixels = np.frombuffer(image.constBits(), dtype=np.uint32).reshape(
            image.height(), image.width()
        )
        middle = image.width() // 2
        left, right = pixels[:, :middle], pixels[:, middle:]
        assert (OVERLAY_BLUE_FLAG.rgb() in left) == blue
        assert (OVERLAY_CAUTION.rgb() in right) == yellow
        assert OVERLAY_CAUTION.rgb() not in left
        assert OVERLAY_BLUE_FLAG.rgb() not in right
        # An inactive half must leave the road visible, including the card.
        if not blue:
            assert not np.any(left >> 24)
        if not yellow:
            assert not np.any(right >> 24)
        assert not texts
    finally:
        dispose(win)
