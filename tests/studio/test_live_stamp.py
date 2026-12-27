"""What is drawn the same many times a second is kept as a picture, and looks the same."""

from __future__ import annotations

import sys
from collections import OrderedDict

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.theme import OVERLAY_GOOD, OVERLAY_TEXT
from lfs_telemetry.studio.widgets import live_modules as lm
from lfs_telemetry.studio.widgets.live_modules import (
    _base,
    _lamp,
    _stamp,
    _symbols,
    _zoom,
    controls,
    tyre_risk,
)
from lfs_telemetry.studio.widgets.live_modules._example import ExampleSource
from lfs_telemetry.studio.widgets.live_tab import _MODULES
from tests.studio._live_fixtures import dispose


@pytest.fixture(scope="module", autouse=True)
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(autouse=True)
def _no_pictures_yet(monkeypatch):
    monkeypatch.setattr(_stamp, "_pictures", OrderedDict())
    monkeypatch.setattr(_stamp, "_taken", 0)


def _directly(p, at, _key, _bounds, paint) -> None:
    p.save()
    p.translate(at)
    paint(p)
    p.restore()


def _pixels(image: QImage) -> np.ndarray:
    image = image.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    shape = image.height(), image.width(), 4
    return np.frombuffer(image.constBits(), np.uint8).reshape(shape).astype(int)


class _Dot:
    """A drawing round the origin that counts how often it is painted."""

    def __init__(self) -> None:
        self.painted = 0

    def bounds(self) -> QRectF:
        return QRectF(-6.0, -4.0, 14.0, 9.0)

    def paint(self, p: QPainter) -> None:
        self.painted += 1
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 120, 40))
        p.drawEllipse(QRectF(-5.3, -3.6, 12.4, 7.9))


def _draw(way, dot, at, *, scale=1.0, turn=0.0, squeeze=1.0, key="dot") -> np.ndarray:
    canvas = QImage(120, 90, QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(QColor(20, 30, 40, 200))
    p = QPainter(canvas)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(scale, scale * squeeze)
    p.rotate(turn)
    way(p, at, key, dot.bounds, dot.paint)
    p.end()
    return _pixels(canvas)


@pytest.mark.parametrize("scale", [0.6, 1.0, 1.25, 1.75])
@pytest.mark.parametrize("at", [QPointF(20, 20), QPointF(20.37, 19.81), QPointF(1.5, 2.25)])
def test_a_stamp_has_the_pixels_of_the_drawing(scale, at):
    dot = _Dot()
    drawn = _draw(_directly, dot, at, scale=scale)
    for _again in range(2):
        stamped = _draw(_stamp.stamp, dot, at, scale=scale)
        assert abs(stamped - drawn).max() <= 2
    assert dot.painted == 2  # directly, and for the picture


def test_it_is_painted_again_only_for_what_would_look_different():
    dot = _Dot()
    _draw(_stamp.stamp, dot, QPointF(20.25, 20.5))
    # Whole pixels away it is the same picture.
    _draw(_stamp.stamp, dot, QPointF(47.25, 33.5))
    assert dot.painted == 1
    for change in ({"at": QPointF(20.75, 20.5)}, {"scale": 1.5}, {"key": "other"}):
        before = dot.painted
        _draw(_stamp.stamp, dot, change.pop("at", QPointF(20.25, 20.5)), **change)
        assert dot.painted == before + 1


@pytest.mark.parametrize("shape", [{"turn": 30.0}, {"squeeze": 1.4}])
def test_what_is_turned_or_out_of_shape_is_drawn_in_its_place(shape):
    dot, at = _Dot(), QPointF(40, 12)
    drawn = _draw(_directly, dot, at, **shape)
    for _again in range(2):
        assert np.array_equal(_draw(_stamp.stamp, dot, at, **shape), drawn)
    assert dot.painted == 3 and not _stamp._pictures


def test_the_pictures_used_longest_ago_make_room_for_the_new_ones(monkeypatch):
    dot = _Dot()
    _draw(_stamp.stamp, dot, QPointF(20, 20), key=0)
    one = _stamp._taken
    assert one > 0
    monkeypatch.setattr(_stamp, "MOST_BYTES", 3 * one)
    for key in (1, 2):
        _draw(_stamp.stamp, dot, QPointF(20, 20), key=key)
    _draw(_stamp.stamp, dot, QPointF(20, 20), key=0)  # seen again: 1 is now the oldest
    _draw(_stamp.stamp, dot, QPointF(20, 20), key=3)
    assert [key for (key, _scale, _inside) in _stamp._pictures] == [2, 0, 3]
    assert _stamp._taken == 3 * one


# ----- The texts -----------------------------------------------------------


@pytest.fixture()
def window():
    win = lm.GearWindow(ExampleSource("gear"))
    yield win
    dispose(win)


def _written(win, text="188", *, size=26.0, colour=OVERLAY_TEXT, font=None) -> np.ndarray:
    canvas = QImage(140, 70, QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(0)
    p = QPainter(canvas)
    font = font or QFont(win._font(size))
    win._draw_text(p, QRectF(10.3, 8.6, 110, 50), _base._CENTRE, text, font, colour)
    p.end()
    return _pixels(canvas)


@pytest.mark.parametrize("opacity", [0, 100])
def test_a_text_is_written_again_only_if_it_changes(window, opacity):
    window.set_opacity_pct(opacity)
    first = _written(window)
    assert len(_stamp._pictures) == 1
    assert np.array_equal(_written(window), first) and len(_stamp._pictures) == 1
    for n, change in enumerate(({"text": "189"}, {"size": 27.0}, {"colour": OVERLAY_GOOD}), 2):
        assert not np.array_equal(_written(window, **change), first)
        assert len(_stamp._pictures) == n


def test_the_dark_edge_is_part_of_the_picture(window):
    window.set_opacity_pct(100)
    plain = _written(window)
    window.set_opacity_pct(0)
    edged = _written(window)
    assert np.count_nonzero(edged[..., 3]) > 1.2 * np.count_nonzero(plain[..., 3])
    window.set_opacity_pct(100)
    assert np.array_equal(_written(window), plain)


def test_a_font_that_goes_on_changing_does_not_change_what_was_written(window):
    window.set_opacity_pct(0)
    font = QFont(window._font(26.0))
    first = _written(window, font=font)
    font.setPointSizeF(12.0)
    assert not np.array_equal(_written(window, font=font), first)
    font.setPointSizeF(QFont(window._font(26.0)).pointSizeF())
    assert np.array_equal(_written(window, font=font), first)
    assert len(_stamp._pictures) == 2


def test_a_small_text_without_an_edge_is_not_worth_a_picture(window):
    window.set_opacity_pct(100)
    _written(window, size=_base.STAMPED_TEXT_FROM_PT / 2)
    assert not _stamp._pictures


# ----- Every layer ---------------------------------------------------------


def _whole(win) -> np.ndarray:
    """The window painted on a picture.

    Straight onto a window, Linux smooths the letters in colour, and those of a
    stamp in grey. On a picture all of them are grey.
    """
    canvas = QImage(win.size(), QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(0)
    p = QPainter(canvas)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
    win._paint_card(p)
    _stale, view = win._state_now()
    win._paint_content(p, view)
    p.end()
    return _pixels(canvas)


@pytest.mark.parametrize("opacity", [0, 85])
@pytest.mark.parametrize("mid", [mid for mid, _label, _factory in _MODULES])
def test_every_layer_looks_as_if_all_of_it_were_drawn_in_its_place(monkeypatch, mid, opacity):
    factory = next(factory for name, _label, factory in _MODULES if name == mid)
    win = factory(ExampleSource(mid), opacity / 100)
    try:
        win._apply_snapshot(win._source.snapshot)
        for scale in (0.7, 1.0, 1.75):
            win.resize(*(round(scale * side) for side in win._default_size))
            _whole(win)  # the pictures are there from now on
            stamped = _whole(win)
            with monkeypatch.context() as direct:
                for module in (_base, _lamp, _symbols, _zoom, controls, tyre_risk):
                    direct.setattr(module, "stamp", _directly)
                drawn = _whole(win)
            assert stamped.shape == drawn.shape and drawn.any()
            # A line of text half way between two pixels can go to either.
            differs = np.count_nonzero(abs(stamped - drawn).max(axis=2) > 24)
            assert differs <= 0.005 * drawn[..., 0].size, scale
    finally:
        dispose(win)
