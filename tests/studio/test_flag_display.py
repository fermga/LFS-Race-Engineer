"""Two pilot lamps show the race flags: always there, and lit while a flag is out."""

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
from tests.studio._live_fixtures import dispose, real_snapshot, show


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def _halves(win) -> tuple[np.ndarray, np.ndarray]:
    """The left and right halves of the picture, as (row, column, RGBA)."""
    image = win.render_to_image().convertToFormat(QImage.Format.Format_RGBA8888)
    pixels = np.frombuffer(image.constBits(), dtype=np.uint8).reshape(
        image.height(), image.width(), 4
    )
    middle = image.width() // 2
    return pixels[:, :middle].copy(), pixels[:, middle:].copy()


def _share(half: np.ndarray, colour) -> float:
    """How much of *half* is exactly *colour*."""
    return float(np.all(half == colour.getRgb(), axis=2).mean())


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
@pytest.mark.parametrize(
    ("blue", "yellow"), [(False, False), (True, False), (False, True), (True, True)]
)
def test_each_lamp_lights_with_its_own_flag_and_neither_needs_text(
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
            left, right = _halves(win)
        # A lit lens is a good part of its half in the exact warning colour.
        assert (_share(left, OVERLAY_BLUE_FLAG) > 0.05) == blue
        assert (_share(right, OVERLAY_CAUTION) > 0.05) == yellow
        for half, own, other, lit in (
            (left, OVERLAY_BLUE_FLAG, OVERLAY_CAUTION, blue),
            (right, OVERLAY_CAUTION, OVERLAY_BLUE_FLAG, yellow),
        ):
            assert not _share(half, other)
            assert lit or not _share(half, own)
        assert not texts
    finally:
        dispose(win)


def test_a_dark_lamp_stays_in_its_ring_and_keeps_a_hint_of_its_colour(qapp):
    """The driver has to know where to look, and which lamp is which, before a flag."""
    source = LiveDataSource()
    source.feed(real_snapshot(traffic={"blue_flag": False, "yellow_flag": False}))
    win = FlagsWindow(source)
    try:
        win.resize(360, 168)
        left, right = _halves(win)
        blue_lens = left[100, 90].astype(int)  # under the shine of the lens
        yellow_lens = right[100, 90].astype(int)
        for lens in (blue_lens, yellow_lens):
            assert lens[3] == 255 and max(lens[:3]) < 110
        assert blue_lens[2] > blue_lens[0] + 20
        assert yellow_lens[0] > yellow_lens[2] + 20
        # The ring of the two is the same metal, and clearer than a dark lens.
        ring = left[84 - 36, 90 - 36].astype(int)
        assert min(ring[:3]) > 140
        assert np.array_equal(ring, right[84 - 36, 90 - 36])
    finally:
        dispose(win)


@pytest.mark.parametrize(
    "lost", [{"insim_connected": False}, {"capture_ended": True}, {"traffic": None}]
)
def test_both_lamps_go_out_when_the_race_data_are_lost(qapp, lost):
    """A lamp that stays lit would announce a flag nobody can confirm."""
    source = LiveDataSource()
    raised = real_snapshot(insim_connected=True, traffic={"blue_flag": True, "yellow_flag": True})
    win = show(FlagsWindow(source))
    try:
        source.feed(raised)
        assert win._build_view() == (True, True)
        source.feed({**raised, **lost})
        assert win._build_view() == (False, False)
        source.feed(raised)
        assert win._build_view() == (True, True)
    finally:
        dispose(win)
