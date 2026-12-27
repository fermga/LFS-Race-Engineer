"""The shapes that the overlay and the Observer page share."""

from __future__ import annotations

import re

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QPointF, QRectF

from lfs_telemetry import signs
from lfs_telemetry.studio.widgets.live_modules._symbols import _ink, svg_path

_SHAPES = {
    "tyre": signs.TYRE_SHAPE,
    "grooves": signs.TYRE_GROOVES,
    "cuts": signs.TYRE_CUTS,
}


def _all_data():
    yield from _SHAPES.items()
    for name, sign in signs.SIGNS.items():
        yield from ((f"{name} {part}", getattr(sign, part)) for part in ("solid", "lines", "back"))


@pytest.mark.parametrize(
    ("name", "data"), [pytest.param(*item, id=item[0]) for item in _all_data()]
)
def test_the_data_has_nothing_a_reader_does_not_know(name, data):
    """Absolute commands only, each with its own numbers and written out every time."""
    pairs = {"M": 1, "L": 1, "Q": 2, "C": 3, "Z": 0}
    number = r"-?\d+(?:\.\d+)?"
    assert re.fullmatch(rf"(?:[MLQCZ](?:{number}(?: {number})*)?)*", data), name
    for command, numbers in re.findall(r"([MLQCZ])([^MLQCZ]*)", data):
        assert len(numbers.split()) == 2 * pairs[command], (command, numbers)
    assert "-0 " not in data and not data.endswith("-0")


@pytest.mark.parametrize("name", signs.SIGNS)
def test_a_sign_is_as_large_as_it_says(name):
    """Whoever places one trusts its box: smaller ink sits off centre and larger is cut."""
    sign = signs.SIGNS[name]
    box = QRectF(*sign.box)
    ink = _ink(name).boundingRect().united(svg_path(sign.back).boundingRect())
    assert box.adjusted(-0.1, -0.1, 0.1, 0.1).contains(ink)
    # Along its longer side it reaches both ends, or leaves the same at each.
    before, after = ink.top() - box.top(), box.bottom() - ink.bottom()
    if box.width() > box.height():
        before, after = ink.left() - box.left(), box.right() - ink.right()
    assert before == pytest.approx(after, abs=0.35) and before < 1.0


def test_the_car_and_its_tyres_fit_the_picture_without_touching():
    wide, high = signs.GRIP_PICTURE
    points = [(signs.GRIP_CAR * x, signs.GRIP_CAR * y) for x, y in signs.CAR_POINTS]
    left, top = map(min, zip(*points, strict=True))
    right, bottom = map(max, zip(*points, strict=True))
    body = QRectF(QPointF(left, top), QPointF(right, bottom))
    tyre = svg_path(signs.TYRE_SHAPE).boundingRect()
    assert (tyre.width(), tyre.height()) == pytest.approx(signs.TYRE)
    x, y = signs.AXLE
    front, rear = tyre.translated(x, -y), tyre.translated(x, y)
    assert front.left() > body.right() and rear.top() > front.bottom()
    # A lit tyre has a glow round it, half of it outside of its edge.
    glow = 17 / 2
    picture = QRectF(-wide / 2, -high / 2, wide, high).adjusted(glow, glow, -glow, -glow)
    assert picture.contains(front) and picture.contains(rear) and picture.contains(body)
