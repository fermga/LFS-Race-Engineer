"""Round dials with a needle, after the instruments of the cars: revs and speed."""

from __future__ import annotations

import math
import time
from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QPointF, QRectF, QSizeF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QFontMetricsF,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QRadialGradient,
)

from ...theme import (
    OVERLAY_BAD,
    OVERLAY_BORDER,
    OVERLAY_CAPTION,
    OVERLAY_CARD,
    OVERLAY_CAUTION,
    OVERLAY_INK,
    OVERLAY_METAL,
    OVERLAY_NEEDLE,
    OVERLAY_TEXT,
)
from .._format import NO_VALUE, format_rpm, format_speed_kmh
from ..live_data_source import LiveDataSource
from ._base import CAPTION_PT, NOTE_PT, _LiveModuleWindow
from .inputs import MIN_REDLINE_RPM, RPM_CAUTION_FROM, RPM_RED_FROM

_CENTRE = int(Qt.AlignmentFlag.AlignCenter)

#: The needle turns clockwise from lower left to lower right. The gap it
#: never crosses, at the bottom, is where the figure is written.
SWEEP_DEG = 270.0
#: Seconds the needle takes to reach a new reading. They come ten times a
#: second: without this it would jump from one to the next.
GLIDE_S = 0.12

# Distances from the centre, in pixels of the design. The window is as wide as
# the ring, which leaves the road clear on a 1080p screen with its task bar.
_SIZE = 196
_RING = 96.0
_ZONE = 90.5
_TICK_OUT = 87.0
_TICK_IN = 76.0
_HALF_TICK_IN = 81.0
_NUMBERS_OUT = 72.0
_TIP = 79.0
_HUB = 9.0


class _DialWindow(_LiveModuleWindow):
    """A numbered scale, a needle over it and the figure in the gap below."""

    #: Of the window: other programs find it by this name.
    TITLE = ""
    #: What the numbers of the scale are, written over the hub.
    LEGEND = ""
    NUMBER_PT = NOTE_PT

    def __init__(self, source: LiveDataSource, *, opacity: float = 0.85) -> None:
        super().__init__(source, size=(_SIZE, _SIZE), title=self.TITLE, opacity=opacity)
        # Where the needle points now, as a share of the scale (``None``
        # without data), and the glide that is taking it to a new reading.
        self._needle: float | None = None
        self._from = self._to = self._since = 0.0
        self._clock = time.monotonic  # tests replace it
        # The parts that do not move, drawn once for the look they have: one
        # set for the screen and one for VR, where the card is another.
        self._stills: dict[bool, tuple[tuple[Any, ...], dict[str, QImage]]] = {}
        self._glide = QTimer(self)
        self._glide.setTimerType(Qt.TimerType.PreciseTimer)
        self._glide.setInterval(20)
        self._glide.timeout.connect(self._move_needle)

    # ----- The scale: what each dial says about itself --------------------

    def _scale(self) -> tuple[float, float, int]:
        """(end of the scale, distance between numbers, ticks in it)."""
        raise NotImplementedError

    def _zones(self) -> tuple[tuple[float, float, QColor], ...]:
        """Coloured stretches of the scale: (from, to, colour), in its unit."""
        return ()

    def _widest(self) -> str:
        """The widest figure: the digits are laid out for it."""
        return "888"

    def _reading(self) -> tuple[str, float, int]:
        """(figure, value in the unit of the scale, warning stage 0 to 2)."""
        raise NotImplementedError

    def _build_view(self) -> tuple[str, float | None, int]:
        """(figure, place of the needle as a share of the scale, warning stage)."""
        text, value, stage = self._reading()
        if text == NO_VALUE:
            return (NO_VALUE, None, 0)  # a needle on the zero would be a reading
        # Kept to half a pixel at the tip: less than that is not worth a repaint.
        step = self._pixel_step(1.0) / math.radians(SWEEP_DEG)
        share = max(0.0, min(1.0, value / self._scale()[0]))
        return (text, round(min(1.0, round(share / step) * step), 5), stage)

    # ----- The movement of the needle -------------------------------------

    def _refresh(self) -> None:
        super()._refresh()
        self._aim()

    def _aim(self) -> None:
        """Send the needle to the reading that has just arrived."""
        place = None if self._shown_state is None else self._shown_state[1][1]
        if place is None or self._needle is None or not self.isVisible():
            self._glide.stop()
            self._needle = place
            return
        going = self._to if self._glide.isActive() else self._needle
        if place != going:
            self._from, self._to, self._since = self._needle, place, self._clock()
            self._glide.start()

    def _move_needle(self) -> None:
        done = (self._clock() - self._since) / GLIDE_S
        if done >= 1.0:
            self._glide.stop()
            self._needle = self._to
        else:
            self._needle = self._from + (self._to - self._from) * max(0.0, done)
        self._revision += 1
        self.update()

    def _rescale(self) -> None:
        """The scale changed: the needle goes straight to its place on the new one."""
        self._glide.stop()
        self._needle = None
        self._invalidate()

    def hideEvent(self, event) -> None:
        self._glide.stop()
        self._needle = None
        super().hideEvent(event)

    # ----- Painting ---------------------------------------------------------

    def _paint_backing(self, p: QPainter) -> None:
        p.drawImage(0, 0, self._still(p, self._paint_disc))

    def _paint_disc(self, p: QPainter) -> None:
        """The card of a dial is its round face, in a metal ring like the lamps."""
        middle = QRectF(self.rect()).center()
        edge = min(self.width(), self.height()) / 2.0 - 0.5
        p.setPen(QPen(OVERLAY_BORDER, 1))
        p.setBrush(self._surface(OVERLAY_CARD))
        p.drawEllipse(middle, edge, edge)
        light = QPointF(self._px(18.0), self._px(54.0))
        ring = QLinearGradient(middle - light, middle + light)
        for at, darker in ((0.0, 100), (0.5, 205), (1.0, 480)):
            ring.setColorAt(at, self._surface(OVERLAY_METAL.darker(darker)))
        p.setPen(QPen(ring, self._px(3.0)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(middle, self._px(_RING), self._px(_RING))

    def _point(self, share: float, distance: float) -> QPointF:
        """The point at *share* of the scale and *distance* from the centre."""
        turn = math.radians((share - 0.5) * SWEEP_DEG)
        reach = self._px(distance)
        middle = QRectF(self.rect()).center()
        return middle + QPointF(math.sin(turn) * reach, -math.cos(turn) * reach)

    def _line(self, p: QPainter, path: QPainterPath, colour: QColor, width: float) -> None:
        """A line of the scale, with the dark edge of the texts when they have it."""
        p.setBrush(Qt.BrushStyle.NoBrush)
        if self._edged():
            edge = QPen(OVERLAY_INK, self._px(width) + max(2.0, self._px(2.0)))
            edge.setCapStyle(Qt.PenCapStyle.SquareCap)
            p.setPen(edge)
            p.drawPath(path)
        pen = QPen(colour, max(1.0, self._px(width)))
        pen.setCapStyle(Qt.PenCapStyle.FlatCap)
        p.setPen(pen)
        p.drawPath(path)

    def _paint_scale(self, p: QPainter) -> None:
        end, step, parts = self._scale()
        middle = QRectF(self.rect()).center()
        reach = self._px(_ZONE)
        box = QRectF(middle.x() - reach, middle.y() - reach, 2.0 * reach, 2.0 * reach)
        zones = self._zones()
        for low, high, colour in zones:
            arc = QPainterPath()
            # Qt measures from three o'clock and against the clock.
            start = 90.0 - (low / end - 0.5) * SWEEP_DEG
            arc.arcMoveTo(box, start)
            arc.arcTo(box, start, -(high - low) / end * SWEEP_DEG)
            self._line(p, arc, colour, 4.0)

        for n in range(int(end / step * parts + 1e-6) + 1):
            value = n * step / parts
            major = n % parts == 0
            colour = OVERLAY_TEXT if major else OVERLAY_CAPTION
            for low, _high, tone in zones:
                if value >= low:
                    colour = tone
            share = value / end
            tick = QPainterPath(self._point(share, _TICK_OUT))
            tick.lineTo(self._point(share, _TICK_IN if major else _HALF_TICK_IN))
            self._line(p, tick, colour, 2.4 if major else 1.4)

    def _paint_numbers(self, p: QPainter) -> None:
        end, step, _parts = self._scale()
        font = self._font(self.NUMBER_PT)
        metrics = QFontMetricsF(font)
        for n in range(int(end / step + 1e-6) + 1):
            text = f"{n * step:g}"
            share = n * step / end
            # The same air between tick and number all round, however wide
            # the number is.
            half = QPointF(metrics.horizontalAdvance(text) / 2.0, metrics.capHeight() / 2.0)
            turn = (share - 0.5) * math.radians(SWEEP_DEG)
            inset = abs(math.sin(turn)) * half.x() + abs(math.cos(turn)) * half.y()
            spot = self._point(share, _NUMBERS_OUT - inset / self._unit())
            room = QRectF(spot.x() - half.x(), spot.y() - half.y(), 2 * half.x(), 2 * half.y())
            self._draw_text(p, room, _CENTRE, text, font, OVERLAY_TEXT)

    def _paint_needle(self, p: QPainter, share: float) -> None:
        middle = QRectF(self.rect()).center()
        ahead = self._point(share, 1.0) - middle
        aside = QPointF(-ahead.y(), ahead.x())
        p.setPen(QPen(OVERLAY_INK, max(1.0, self._px(1.0))))
        p.setBrush(OVERLAY_NEEDLE)
        p.drawPolygon(
            QPolygonF(
                [
                    middle + aside * 2.8,
                    middle + ahead * _TIP + aside * 1.0,
                    middle + ahead * _TIP - aside * 1.0,
                    middle - aside * 2.8,
                ]
            )
        )

    def _paint_face(self, p: QPainter) -> None:
        """What is under the needle."""
        px = self._px
        middle = QRectF(self.rect()).center()
        self._paint_scale(p)
        legend = QRectF(middle.x() - px(40), middle.y() - px(37), px(80), px(18))
        self._draw_text(p, legend, _CENTRE, self.LEGEND, self._font(CAPTION_PT), OVERLAY_CAPTION)

    def _paint_front(self, p: QPainter) -> None:
        """What is over it: the hub, and the numbers, so that no reading hides one."""
        self._paint_numbers(p)
        px = self._px
        middle = QRectF(self.rect()).center()
        cap = QRadialGradient(middle, px(_HUB), middle - QPointF(px(2), px(4)))
        cap.setColorAt(0.0, OVERLAY_METAL.darker(150))
        cap.setColorAt(1.0, OVERLAY_METAL.darker(330))
        p.setPen(QPen(OVERLAY_INK, max(1.0, px(1.2))))
        p.setBrush(cap)
        p.drawEllipse(middle, px(_HUB), px(_HUB))

    def _still(self, p: QPainter, paint: Callable[[QPainter], None]) -> QImage:
        """What *paint* draws, kept until the window changes size or look.

        The needle moves fifty times a second and nothing else does.
        """
        sharpness = p.deviceTransform().m11()
        size = QSizeF(self.size()) * sharpness
        look = (size, sharpness, self._card_opacity(), self._scale(), self._zones())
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
            layers[paint.__name__] = layer
        return layer

    def _paint_content(self, p: QPainter, view: tuple[str, float | None, int]) -> None:
        text, place, stage = view
        px = self._px
        middle = QRectF(self.rect()).center()
        p.drawImage(0, 0, self._still(p, self._paint_face))
        self._draw_value(
            p,
            QRectF(middle.x() - px(46), middle.y() + px(54), px(92), px(30)),
            text,
            unit="",
            template=self._widest(),
            colour=(OVERLAY_TEXT, OVERLAY_CAUTION, OVERLAY_BAD)[stage],
            base_pt=20.0,
            clock=True,
        )
        if place is not None:
            self._paint_needle(p, place if self._needle is None else self._needle)
        p.drawImage(0, 0, self._still(p, self._paint_front))


class RpmDialWindow(_DialWindow):
    """The rev counter. Its red starts where the shift lights begin to flash."""

    MODULE_ID = "rpm_dial"
    TITLE = "LFS Live - rev counter"
    LEGEND = "×1000"
    NUMBER_PT = 14.0

    def __init__(
        self, source: LiveDataSource, *, opacity: float = 0.85, redline: float = 8000.0
    ) -> None:
        super().__init__(source, opacity=opacity)
        self._redline = max(MIN_REDLINE_RPM, float(redline))

    def set_rpm_redline(self, rpm: float) -> None:
        self._redline = max(MIN_REDLINE_RPM, float(rpm))
        self._rescale()

    def _scale(self) -> tuple[float, float, int]:
        # Up to a whole number past the red line, so that the needle has
        # somewhere to go when the engine is taken over it.
        end = math.ceil(self._redline / 1000.0 + 0.5)
        return (float(end), 1.0, 2) if end <= 11 else (float(end + end % 2), 2.0, 2)

    def _zones(self) -> tuple[tuple[float, float, QColor], ...]:
        line = self._redline / 1000.0
        red = line * RPM_RED_FROM
        return (
            (line * RPM_CAUTION_FROM, red, OVERLAY_CAUTION),
            (red, self._scale()[0], OVERLAY_BAD),
        )

    def _widest(self) -> str:
        return "8888" if self._scale()[0] < 10.0 else "88888"

    def _reading(self) -> tuple[str, float, int]:
        rpm = self._snap.get("view_rpm")
        text = format_rpm(rpm)
        if rpm is None or text == NO_VALUE:
            return (NO_VALUE, 0.0, 0)
        share = float(rpm) / self._redline
        return (text, float(rpm) / 1000.0, (share >= RPM_CAUTION_FROM) + (share >= RPM_RED_FROM))


class SpeedDialWindow(_DialWindow):
    """The speedometer. Past the end of its scale the figure still follows the car."""

    MODULE_ID = "speed_dial"
    TITLE = "LFS Live - speedometer"
    LEGEND = "km/h"

    def __init__(
        self, source: LiveDataSource, *, opacity: float = 0.85, full_scale_kmh: float = 300.0
    ) -> None:
        super().__init__(source, opacity=opacity)
        self._full_scale_kmh = max(50.0, float(full_scale_kmh))

    def set_full_scale_kmh(self, kmh: float) -> None:
        self._full_scale_kmh = max(50.0, float(kmh))
        self._rescale()

    def _scale(self) -> tuple[float, float, int]:
        # A tick every 10 km/h, and never more numbers than can be read.
        by_twenty = self._full_scale_kmh <= 200.0 and self._full_scale_kmh % 20.0 == 0.0
        return (self._full_scale_kmh, 20.0, 2) if by_twenty else (self._full_scale_kmh, 50.0, 5)

    def _reading(self) -> tuple[str, float, int]:
        kmh = self._snap.get("view_speed_kmh")
        text = format_speed_kmh(kmh)
        return (text, 0.0 if kmh is None or text == NO_VALUE else float(kmh), 0)
