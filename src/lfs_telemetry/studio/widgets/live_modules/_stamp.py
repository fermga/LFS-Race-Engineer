"""Small drawings kept as pictures, for what is drawn the same many times a second.

A text with its dark edge is written nine times, and a lamp takes three
gradients: stamping their picture costs a tenth of that, or less.
"""

from __future__ import annotations

import math
from collections import OrderedDict
from collections.abc import Callable, Hashable

from PySide6.QtCore import QPoint, QPointF, QRectF
from PySide6.QtGui import QImage, QPainter

#: What all the pictures may take together. Those used longest ago go first.
MOST_BYTES = 16_000_000

_pictures: OrderedDict[Hashable, QImage] = OrderedDict()
_taken = 0


def stamp(
    p: QPainter,
    at: QPointF,
    key: Hashable,
    bounds: Callable[[], QRectF],
    paint: Callable[[QPainter], None],
) -> None:
    """Draw at *at* what *paint* does round the origin, painted only the first time.

    *key* tells it from everything else that is stamped. Nothing is drawn out
    of *bounds*, which is asked for when there is no picture yet.
    """
    to_device = p.deviceTransform()
    scale = to_device.m11()
    if to_device.isRotating() or scale <= 0 or not math.isclose(scale, to_device.m22()):
        p.save()  # turned or out of shape: no picture fits
        p.translate(at)
        paint(p)
        p.restore()
        return
    place = to_device.map(at)
    x, y = math.floor(place.x()), math.floor(place.y())
    inside = (place.x() - x, place.y() - y)
    full_key = (key, scale, inside)
    picture = _pictures.get(full_key)
    if picture is None:
        picture = _picture(bounds(), scale, QPointF(*inside), paint, p.renderHints())
        _keep(full_key, picture)
    else:
        _pictures.move_to_end(full_key)
    if not picture.isNull():
        corner = picture.offset()
        whole = QPointF(x + corner.x() - place.x(), y + corner.y() - place.y())
        p.drawImage(at + whole / scale, picture)


def _picture(
    bounds: QRectF,
    scale: float,
    inside: QPointF,
    paint: Callable[[QPainter], None],
    hints: QPainter.RenderHint,
) -> QImage:
    """What *paint* does, with the origin at *inside* of a pixel. Its offset is
    how many pixels from that one its corner is."""
    left, top = math.floor(bounds.left() * scale) - 1, math.floor(bounds.top() * scale) - 1
    right, foot = math.ceil(bounds.right() * scale) + 2, math.ceil(bounds.bottom() * scale) + 2
    picture = QImage(right - left, foot - top, QImage.Format.Format_ARGB32_Premultiplied)
    if picture.isNull():
        return picture  # nothing to draw, or no room for it
    picture.fill(0)  # clear
    picture.setDevicePixelRatio(scale)
    picture.setOffset(QPoint(left, top))
    brush = QPainter(picture)
    brush.setRenderHints(hints)
    brush.translate((inside - QPointF(left, top)) / scale)
    paint(brush)
    brush.end()
    return picture


def _keep(key: Hashable, picture: QImage) -> None:
    global _taken
    _pictures[key] = picture
    _taken += picture.sizeInBytes()
    while _taken > MOST_BYTES and len(_pictures) > 1:
        _taken -= _pictures.popitem(last=False)[1].sizeInBytes()
