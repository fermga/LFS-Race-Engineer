"""The round instruments of the overlay: a face in a metal ring, with or without a glass."""

from __future__ import annotations

import math
from collections.abc import Callable
from functools import lru_cache
from typing import Any

import numpy as np
from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, QSizeF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen

from ....signs import (
    DIAL_GLASS,
    DIAL_LAMPS,
    SIDE_LAMP,
    SIDE_LAMP_DEG,
    SIDE_LAMP_EDGE,
    SIDE_LAMP_GLOW,
    SIDE_LAMP_HALO,
)
from ...theme import (
    OVERLAY_BORDER,
    OVERLAY_CAPTION,
    OVERLAY_CARD,
    OVERLAY_INK,
    OVERLAY_INSET,
    OVERLAY_LINE,
    OVERLAY_METAL,
)
from ..live_data_source import LiveDataSource
from ._base import DEFAULT_OPACITY, _LiveModuleWindow

# In pixels of the design, from the middle: the edge of the face and its ring.
_EDGE = 98.0
_RING = 96.0


@lru_cache(maxsize=8)
def _cut_circle(reach: float, foot: float) -> QPainterPath:
    """A circle round the origin, cut straight at *foot* if that is inside it."""
    path = QPainterPath()
    if foot >= reach:
        path.addEllipse(QPointF(), reach, reach)
        return path
    box = QRectF(-reach, -reach, 2 * reach, 2 * reach)
    end = -math.degrees(math.asin(foot / reach))  # Qt measures from three o'clock, upwards
    path.arcMoveTo(box, end)
    path.arcTo(box, end, 180.0 - 2 * end)
    path.closeSubpath()
    return path


def _cropped(image: QImage) -> QImage:
    """*image* without the clear margins round it. Its offset says where it goes."""
    drawn = np.frombuffer(image.constBits(), np.uint32).reshape(image.height(), -1) != 0
    down, across = np.flatnonzero(drawn.any(axis=1)), np.flatnonzero(drawn.any(axis=0))
    if not down.size:
        return QImage()
    first = QPoint(int(across[0]), int(down[0]))
    part = image.copy(QRect(first, QPoint(int(across[-1]), int(down[-1]))))
    part.setOffset(first)
    return part


class _RoundWindow(_LiveModuleWindow):
    """An instrument of the dashboard: a round face in a metal ring."""

    #: Of the window: other programs find it by this name.
    TITLE = ""
    #: As wide as the ring, which leaves the road clear on a 1080p screen with
    #: its task bar.
    SIZE = (196, 196)

    def __init__(self, source: LiveDataSource, *, opacity: float = DEFAULT_OPACITY) -> None:
        super().__init__(source, size=self.SIZE, title=self.TITLE, opacity=opacity)
        # The parts that do not move, drawn once for the look they have: one
        # set for the screen and one for VR, where the card is another.
        self._stills: dict[bool, tuple[tuple[Any, ...], dict[str, QImage]]] = {}

    def _look(self) -> tuple[Any, ...]:
        """What changes the parts that do not move, besides the size and the card."""
        return ()

    def _middle(self) -> QPointF:
        """What the instrument is round."""
        return QRectF(self.rect()).center()

    def _outline(self, reach: float) -> QPainterPath:
        """The shape of the face, *reach* pixels from the middle."""
        outline = QPainterPath()
        outline.addEllipse(self._middle(), reach, reach)
        return outline

    def _paint_face(self, p: QPainter) -> None:
        """What never moves, under all that does."""

    def _paint_backing(self, p: QPainter) -> None:
        # The face comes with the card, unless it has to fade: without data.
        self._draw_still(p, self._paint_disc if self._stale else self._paint_dial)

    def _paint_ground(self, p: QPainter) -> None:
        """The face, where the card did not bring it."""
        if self._stale or self._card_opacity() <= 0:
            self._draw_still(p, self._paint_face)

    def _paint_dial(self, p: QPainter) -> None:
        p.save()
        self._paint_disc(p)
        p.restore()
        self._paint_face(p)

    def _paint_disc(self, p: QPainter) -> None:
        """The card is the face, in a metal ring like the lamps."""
        middle = self._middle()
        p.setPen(QPen(OVERLAY_BORDER, 1))
        p.setBrush(self._surface(OVERLAY_CARD))
        p.drawPath(self._outline(self._px(_EDGE) - 0.5))
        light = QPointF(self._px(18.0), self._px(54.0))
        ring = QLinearGradient(middle - light, middle + light)
        for at, darker in ((0.0, 100), (0.5, 205), (1.0, 480)):
            ring.setColorAt(at, self._surface(OVERLAY_METAL.darker(darker)))
        p.setPen(QPen(ring, self._px(3.0)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(self._outline(self._px(_RING)))

    def _draw_still(self, p: QPainter, paint: Callable[[QPainter], None]) -> None:
        """Draw what *paint* does, painted once until the window changes size or look.

        What moves over it does so many times a second.
        """
        still = self._still(p, paint)
        if not still.isNull():
            p.drawImage(QPointF(still.offset()) / still.devicePixelRatio(), still)

    def _still(self, p: QPainter, paint: Callable[[QPainter], None]) -> QImage:
        """The picture of :meth:`_draw_still`, null if there is nothing on it."""
        sharpness = p.deviceTransform().m11()
        size = QSizeF(self.size()) * sharpness
        look = (size, sharpness, self._card_opacity(), *self._look())
        if self._exporting not in self._stills or self._stills[self._exporting][0] != look:
            self._stills[self._exporting] = (look, {})
        layers = self._stills[self._exporting][1]
        layer = layers.get(paint.__name__)
        if layer is None:
            layer = QImage(
                math.ceil(size.width()),
                math.ceil(size.height()),
                QImage.Format.Format_ARGB32_Premultiplied,
            )
            layer.setDevicePixelRatio(sharpness)
            layer.fill(0)  # clear
            brush = QPainter(layer)
            brush.setRenderHints(p.renderHints())
            paint(brush)
            brush.end()
            layer = layers[paint.__name__] = _cropped(layer)
        return layer


class _GlassWindow(_RoundWindow):
    """An instrument with a glass in the middle.

    What is behind it is drawn in pixels of the design, from the centre:
    :meth:`_to_design`.
    """

    #: From the centre to the edge of the glass.
    GLASS = DIAL_GLASS
    #: How far below the centre it is cut straight, to leave room under it.
    FOOT = math.inf

    def _to_design(self, p: QPainter) -> None:
        p.translate(self._middle())
        p.scale(self._unit(), self._unit())

    def _glass(self) -> QPainterPath:
        return _cut_circle(self.GLASS, self.FOOT)

    def _paint_face(self, p: QPainter) -> None:
        """The ground of the glass."""
        self._to_design(p)
        p.fillPath(self._glass(), self._surface(OVERLAY_INSET.darker(175)))

    def _paint_rim(self, p: QPainter) -> None:
        """The edge of the glass."""
        self._to_design(p)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for colour, width in ((OVERLAY_INK, 2.2), (OVERLAY_BORDER, 0.8)):
            p.setPen(QPen(self._surface(colour), width))
            p.drawPath(self._glass())

    def _paint_cross(self, p: QPainter) -> None:
        """Which way is ahead and which aside: a cross, and marks round the edge."""
        reach = self.GLASS
        p.setPen(QPen(OVERLAY_BORDER, 1.0, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(0.0, -reach), QPointF(0.0, reach))
        p.drawLine(QPointF(-reach, 0.0), QPointF(reach, 0.0))
        for n in range(12):
            major = n % 3 == 0
            p.setPen(QPen(OVERLAY_CAPTION if major else OVERLAY_LINE, 2.0 if major else 1.0))
            p.drawLine(QPointF(0.0, -reach), QPointF(0.0, (6.0 if major else 3.0) - reach))
            p.rotate(30.0)


class _SidesWindow(_GlassWindow):
    """A glass with a lamp on each side, for what happens there."""

    def _paint_face(self, p: QPainter) -> None:
        """The ground of the glass and the two lamps, off."""
        super()._paint_face(p)
        for on_right in (False, True):
            _paint_lamp(p, on_right, SIDE_LAMP_DEG, self._surface(OVERLAY_INK), SIDE_LAMP_EDGE)
            _paint_lamp(p, on_right, SIDE_LAMP_DEG, self._inset(), SIDE_LAMP)

    def _light(
        self,
        p: QPainter,
        colour: QColor,
        *,
        on_right: bool,
        half_deg: float = SIDE_LAMP_DEG,
        strength: float = 1.0,
    ) -> None:
        """One lamp, lit. With no card behind it, it has the dark edge of the texts."""
        layers = [(colour, SIDE_LAMP_GLOW, SIDE_LAMP_HALO), (colour, 1.0, SIDE_LAMP)]
        if self._edged():
            layers.insert(1, (OVERLAY_INK, 1.0, SIDE_LAMP_EDGE))
        p.save()
        self._to_design(p)
        for tone, alpha, width in layers:
            light = QColor(tone)
            light.setAlphaF(alpha * strength)
            _paint_lamp(p, on_right, half_deg, light, width)
        p.restore()


def _paint_lamp(p: QPainter, on_right: bool, half_deg: float, colour: QColor, width: float) -> None:
    box = QRectF(-DIAL_LAMPS, -DIAL_LAMPS, 2 * DIAL_LAMPS, 2 * DIAL_LAMPS)
    start = (0.0 if on_right else 180.0) - half_deg
    arc = QPainterPath()
    arc.arcMoveTo(box, start)
    arc.arcTo(box, start, 2 * half_deg)
    pen = QPen(colour, width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.strokePath(arc, pen)
