"""The pedals and the steering wheel, as the driver works them.

Observer draws the same shapes for the engineer: both come from
:mod:`lfs_telemetry.signs`.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen

from ....signs import (
    PEDAL_GROOVES,
    PEDAL_HEIGHT,
    PEDALS,
    WHEEL_GRIPS,
    WHEEL_HUB,
    WHEEL_MARK,
    WHEEL_RADIUS,
    WHEEL_RIM,
    WHEEL_SPOKES,
    wheel_turn,
)
from ...theme import (
    OVERLAY_ABSENT,
    OVERLAY_CAPTION,
    OVERLAY_INK,
    OVERLAY_INSET,
    OVERLAY_LINE,
    OVERLAY_TEXT,
    PEDAL_COLORS,
    WHEEL_MARK_COLOR,
)
from .._format import NO_VALUE, format_pedal, format_steer
from ..live_data_source import LiveDataSource
from ._base import CAPTION_PT, _LiveModuleWindow
from ._glide import Glide
from ._stamp import stamp
from ._symbols import svg_path

_CENTRE = int(Qt.AlignmentFlag.AlignCenter)
_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
_RIGHT = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

#: What is left of a drawing without a reading.
_ABSENT_OPACITY = 0.38
#: Centre of each pedal and of the wheel, from the left of the window.
_PEDAL_X = {"clutch": 26.0, "brake": 62.0, "throttle": 97.0}
_WHEEL_X = 157.0
#: Their size, in that of the drawings of :mod:`lfs_telemetry.signs`.
_PEDAL_SIZE, _WHEEL_SIZE = 0.94, 0.87

# Per cent of each pedal, degrees of the front wheels and side they turn to;
# then how full each pedal is, from 0 to 1, and the degrees again, to the left.
_ControlsView = tuple[tuple[str, ...], str, int, tuple[float, ...], float]


class ControlsWindow(_LiveModuleWindow):
    """Clutch, brake and throttle, each as full as it is down, and the steering wheel."""

    MODULE_ID = "controls"

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=(200, 84),
            title="LFS Live - controls",
            opacity=opacity,
        )
        self._glides = tuple(Glide() for _ in (*PEDALS, "wheel"))

    def _build_view(self) -> _ControlsView:
        """The side is that of LFS: 1 to the left, -1 to the right and 0 for
        wheels that read as straight."""
        pedals = tuple(format_pedal(self._snap.get(f"view_{name}")) for name in PEDALS)
        angle = self._snap.get("view_steer_deg")
        steer = format_steer(angle)
        side = 0 if angle is None or steer in (NO_VALUE, "0.0") else 1 if angle > 0 else -1
        levels = tuple(
            0.0 if text == NO_VALUE else float(self._live(f"view_{name}"))
            for name, text in zip(PEDALS, pedals, strict=True)
        )
        turned = 0.0 if steer == NO_VALUE else float(self._live("view_steer_deg"))
        return pedals, steer, side, *self._kept(levels, turned)

    def _kept(self, levels: tuple[float, ...], turned: float) -> tuple[tuple[float, ...], float]:
        """The levels and the angle, to half a pixel on the pedals and round the wheel."""
        full = max(1, round(2.0 * self._px(_PEDAL_SIZE * PEDAL_HEIGHT)))
        rim = 2.0 * self._px(_WHEEL_SIZE * WHEEL_RADIUS) * math.radians(wheel_turn(1.0))
        return (
            tuple(round(round(level * full) / full, 4) for level in levels),
            round(round(turned * rim) / rim, 3),
        )

    def _moving(self) -> bool:
        pedals, steer, *_ = self._build_view()
        return any(text != NO_VALUE for text in (*pedals, steer))

    def _in_motion(self, view: _ControlsView) -> _ControlsView:
        now = self._source.moment
        *levels, turned = (
            glide.to(place, now)
            for glide, place in zip(self._glides, (*view[3], view[4]), strict=True)
        )
        return *view[:3], *self._kept(tuple(levels), turned)

    def _paint_content(self, p: QPainter, view: _ControlsView) -> None:
        pedals, steer, side, levels, turned = view
        px = self._px
        # Around the middle, so that a window of another shape keeps them together.
        p.translate((self.width() - px(200.0)) / 2.0, (self.height() - px(84.0)) / 2.0)
        font = self._font(CAPTION_PT)
        faded, edged = p.opacity() * _ABSENT_OPACITY, self._edged()

        def figure(x: float, text: str, unit: str) -> QRectF:
            room = QRectF(px(x - 24.0), px(4.0), px(48.0), px(16.0))
            absent = text == NO_VALUE
            colour = OVERLAY_ABSENT if absent else OVERLAY_TEXT
            self._draw_text(p, room, _CENTRE, text if absent else text + unit, font, colour)
            return room

        for (name, x), text, level in zip(_PEDAL_X.items(), pedals, levels, strict=True):
            figure(x, text, "%")
            absent = text == NO_VALUE
            p.save()
            if absent:
                p.setOpacity(faded)
            p.translate(px(x), px(49.5))
            p.scale(px(_PEDAL_SIZE), px(_PEDAL_SIZE))
            paint_pedal(p, name, level, edged=edged)
            p.restore()

        room = figure(_WHEEL_X, steer, "\u00b0")
        if side:
            # Beside the figure, which stays where it is.
            beside = room.adjusted(px(-3.0), 0.0, px(3.0), 0.0)
            arrow, flags = ("\u2190", _LEFT) if side > 0 else ("\u2192", _RIGHT)
            self._draw_text(p, beside, flags, arrow, font, OVERLAY_TEXT)
        absent = steer == NO_VALUE
        p.save()
        if absent:
            p.setOpacity(faded)
        p.translate(px(_WHEEL_X), px(49.5))
        p.scale(px(_WHEEL_SIZE), px(_WHEEL_SIZE))
        paint_wheel(p, turned, edged=edged)
        p.restore()


def paint_pedal(p: QPainter, name: str, level: float, *, edged: bool = False) -> None:
    """A pedal around the origin, in the units of its drawing, full up to *level* (0 to 1)."""
    colour, shape = PEDAL_COLORS[name], svg_path(PEDALS[name])

    def under(p: QPainter) -> None:
        if edged:
            p.strokePath(shape, QPen(OVERLAY_INK, 5.0))
        p.fillPath(shape, OVERLAY_INSET)

    def over(p: QPainter) -> None:
        groove = QColor(OVERLAY_INK)
        groove.setAlphaF(0.8)
        line = QPen(groove, 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        p.strokePath(svg_path(PEDAL_GROOVES[name]), line)
        p.strokePath(shape, QPen(colour, 2.0))

    def bounds() -> QRectF:
        return shape.boundingRect().adjusted(-3.0, -3.0, 3.0, 3.0)

    stamp(p, QPointF(), ("pedal", name, edged), bounds, under)
    if level > 0:
        p.save()
        height = PEDAL_HEIGHT * level
        p.setClipRect(
            QRectF(-PEDAL_HEIGHT, PEDAL_HEIGHT / 2.0 - height, 2.0 * PEDAL_HEIGHT, height),
            Qt.ClipOperation.IntersectClip,
        )
        p.fillPath(shape, colour)
        p.restore()
    stamp(p, QPointF(), ("pedal, over", name), bounds, over)


def paint_wheel(p: QPainter, steer_deg: float, *, edged: bool = False) -> None:
    """The steering wheel around the origin, for an angle of the front wheels, positive left."""
    p.save()
    p.rotate(-wheel_turn(steer_deg))
    rim, spokes = svg_path(WHEEL_RIM), svg_path(WHEEL_SPOKES)
    if edged:
        p.setPen(QPen(OVERLAY_INK, 4.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(rim)
        p.drawPath(spokes)
    metal = QPen(OVERLAY_CAPTION, 1.4)
    for path, pen, fill in (
        (spokes, QPen(OVERLAY_INK, 1.0), OVERLAY_LINE),
        (rim, metal, OVERLAY_INSET),
        (svg_path(WHEEL_GRIPS), metal, OVERLAY_INSET.darker(160)),
        (svg_path(WHEEL_MARK), QPen(OVERLAY_INK, 0.8), WHEEL_MARK_COLOR),
    ):
        p.setPen(pen)
        p.setBrush(fill)
        p.drawPath(path)
    p.setPen(metal)
    p.setBrush(OVERLAY_INSET)
    p.drawEllipse(QPointF(), WHEEL_HUB, WHEEL_HUB)
    p.restore()


__all__ = ["ControlsWindow", "paint_pedal", "paint_wheel"]
