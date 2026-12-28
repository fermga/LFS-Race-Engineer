"""Round dials with a needle, after the instruments of the cars: revs and speed."""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFontMetricsF,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QRadialGradient,
)

from ....signs import (
    GAUGE,
    REV_LIMIT_RPM,
    RPM_CAUTION_FROM,
    RPM_RED_FROM,
    SPEED_SCALE_KMH,
    GaugeScale,
    rev_scale,
    speed_scale,
)
from ...theme import (
    OVERLAY_BAD,
    OVERLAY_CAPTION,
    OVERLAY_CAUTION,
    OVERLAY_GOOD,
    OVERLAY_INK,
    OVERLAY_METAL,
    OVERLAY_NEEDLE,
    OVERLAY_TEXT,
)
from .._format import NO_VALUE, format_rpm, format_speed_kmh
from ..live_data_source import LiveDataSource
from ._base import CAPTION_PT, CENTRE, DEFAULT_OPACITY, NOTE_PT
from ._glide import Glide
from ._round import _RoundWindow
from .inputs import MIN_REV_LIMIT_RPM

_ZONES = {"good": OVERLAY_GOOD, "caution": OVERLAY_CAUTION, "bad": OVERLAY_BAD}


class _DialWindow(_RoundWindow):
    """A numbered scale, a needle over it and the figure in the gap below."""

    #: The needle turns clockwise from lower left to lower right. The gap it
    #: never crosses, at the bottom, is where the figure is written.
    SWEEP_DEG = GAUGE.sweep
    #: How far from the middle the needle starts. From there it has a hub.
    NEEDLE_FROM = 0.0
    #: The least time the needle takes to a new reading, seconds.
    DAMPING_S = 0.04
    #: What the numbers of the scale are, written over the hub.
    LEGEND = ""
    NUMBER_PT = NOTE_PT

    def __init__(self, source: LiveDataSource, *, opacity: float = DEFAULT_OPACITY) -> None:
        super().__init__(source, opacity=opacity)
        self._needle = Glide(self.DAMPING_S)

    # ----- The scale: what each dial says about itself --------------------

    def _scale(self) -> GaugeScale:
        raise NotImplementedError

    def _look(self) -> tuple[Any, ...]:
        return self._scale()

    def _share_of(self, value: float) -> float:
        """How far along the scale *value* is: 0 at its start and 1 at its end."""
        low, high, *_rest = self._scale()
        return (value - low) / (high - low)

    def _widest(self) -> str:
        """The widest figure: the digits are laid out for it."""
        return "888"

    def _reading(self) -> tuple[str, float, int]:
        """(figure, value the needle points at in the unit of the scale, warning stage 0 to 2)."""
        raise NotImplementedError

    def _build_view(self) -> tuple[str, float | None, int]:
        """(figure, place of the needle as a share of the scale, warning stage)."""
        text, value, stage = self._reading()
        if text == NO_VALUE:
            return (NO_VALUE, None, 0)  # a needle on the zero would be a reading
        return (text, self._kept(self._share_of(value)), stage)

    def _kept(self, share: float) -> float:
        """*share* to half a pixel at the tip: less than that is not worth a repaint.

        Counted from the zero, where the needle has to be exact.
        """
        step = self._pixel_step(1.0) / math.radians(self.SWEEP_DEG)
        zero = self._share_of(0.0)
        share = zero + round((share - zero) / step) * step
        return round(max(0.0, min(1.0, share)), 5)

    # ----- The movement of the needle -------------------------------------

    def _moving(self) -> bool:
        return self._build_view()[1] is not None

    def _in_motion(self, view: tuple[str, float | None, int]) -> tuple[str, float | None, int]:
        text, place, stage = view
        if place is None:
            return view
        return (text, self._kept(self._needle.to(place, self._source.moment)), stage)

    def _rescale(self) -> None:
        """The scale changed: the needle goes straight to its place on the new one."""
        self._needle = Glide(self.DAMPING_S)
        self._invalidate()

    # ----- Painting ---------------------------------------------------------

    def _point(self, share: float, distance: float) -> QPointF:
        """The point at *share* of the scale and *distance* from the centre."""
        turn = math.radians((share - 0.5) * self.SWEEP_DEG)
        reach = self._px(distance)
        return self._middle() + QPointF(math.sin(turn) * reach, -math.cos(turn) * reach)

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

    def _steps(self, parts: int) -> list[float]:
        """The values that have a mark, with *parts* of them for each number."""
        low, high, step, *_rest = self._scale()
        return [low + n * step / parts for n in range(int((high - low) / step * parts + 1e-6) + 1)]

    def _tick_colour(self, value: float, major: bool) -> QColor:
        """From the start of a coloured stretch on, the marks have its colour."""
        colour = OVERLAY_TEXT if major else OVERLAY_CAPTION
        for low, _high, tone in self._scale().zones:
            if value >= low:
                colour = _ZONES[tone]
        return colour

    def _paint_scale(self, p: QPainter) -> None:
        scale = self._scale()
        middle, reach = self._middle(), self._px(GAUGE.zone)
        box = QRectF(middle.x() - reach, middle.y() - reach, 2.0 * reach, 2.0 * reach)
        for low, high, tone in scale.zones:
            arc = QPainterPath()
            # Qt measures from three o'clock and against the clock.
            start, end = (90.0 - (self._share_of(at) - 0.5) * self.SWEEP_DEG for at in (low, high))
            arc.arcMoveTo(box, start)
            arc.arcTo(box, start, end - start)
            self._line(p, arc, _ZONES[tone], 4.0)
        for n, value in enumerate(self._steps(scale.parts)):
            major, share = n % scale.parts == 0, self._share_of(value)
            tick = QPainterPath(self._point(share, GAUGE.tick_out))
            tick.lineTo(self._point(share, GAUGE.tick_in if major else GAUGE.half_tick_in))
            self._line(p, tick, self._tick_colour(value, major), 2.4 if major else 1.4)

    def _paint_numbers(self, p: QPainter) -> None:
        font = self._font(self.NUMBER_PT)
        metrics = QFontMetricsF(font)
        for value in self._steps(1):
            text, share = f"{abs(value):g}", self._share_of(value)
            # The same air between tick and number all round, however wide
            # the number is.
            half = QPointF(metrics.horizontalAdvance(text) / 2.0, metrics.capHeight() / 2.0)
            turn = (share - 0.5) * math.radians(self.SWEEP_DEG)
            inset = abs(math.sin(turn)) * half.x() + abs(math.cos(turn)) * half.y()
            spot = self._point(share, GAUGE.numbers_out - inset / self._unit())
            room = QRectF(spot.x() - half.x(), spot.y() - half.y(), 2 * half.x(), 2 * half.y())
            self._draw_text(p, room, CENTRE, text, font, OVERLAY_TEXT)

    def _paint_needle(self, p: QPainter, share: float) -> None:
        middle = self._middle()
        ahead = self._point(share, 1.0) - middle
        aside = QPointF(-ahead.y(), ahead.x())
        start, tip = middle + ahead * self.NEEDLE_FROM, middle + ahead * GAUGE.tip
        p.setPen(QPen(OVERLAY_INK, max(1.0, self._px(1.0))))
        p.setBrush(OVERLAY_NEEDLE)
        p.drawPolygon(
            QPolygonF([start + aside * 2.8, tip + aside, tip - aside, start - aside * 2.8])
        )

    def _paint_face(self, p: QPainter) -> None:
        """What is under the needle."""
        self._paint_scale(p)
        if self.LEGEND:
            px, middle = self._px, self._middle()
            legend = QRectF(middle.x() - px(40), middle.y() - px(37), px(80), px(18))
            font = self._font(CAPTION_PT)
            self._draw_text(p, legend, CENTRE, self.LEGEND, font, OVERLAY_CAPTION)

    def _paint_front(self, p: QPainter) -> None:
        """What is over it: the hub, and the numbers, so that no reading hides one."""
        self._paint_numbers(p)
        if self.NEEDLE_FROM:
            return
        px, middle, hub = self._px, self._middle(), self._px(GAUGE.hub)
        cap = QRadialGradient(middle, hub, middle - QPointF(px(2), px(4)))
        cap.setColorAt(0.0, OVERLAY_METAL.darker(150))
        cap.setColorAt(1.0, OVERLAY_METAL.darker(330))
        p.setPen(QPen(OVERLAY_INK, max(1.0, px(1.2))))
        p.setBrush(cap)
        p.drawEllipse(middle, hub, hub)

    def _paint_figure(self, p: QPainter, text: str, stage: int) -> None:
        px, middle = self._px, self._middle()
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

    def _paint_content(self, p: QPainter, view: tuple[str, float | None, int]) -> None:
        text, place, stage = view
        self._paint_ground(p)
        self._paint_figure(p, text, stage)
        if place is not None:
            self._paint_needle(p, place)
        self._draw_still(p, self._paint_front)


class RpmDialWindow(_DialWindow):
    """The rev counter. Its red starts where the shift lights begin to flash."""

    MODULE_ID = "rpm_dial"
    TITLE = "LFS Live - rev counter"
    LEGEND = "×1000"
    NUMBER_PT = 14.0

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = DEFAULT_OPACITY,
        rev_limit: float = REV_LIMIT_RPM,
    ) -> None:
        super().__init__(source, opacity=opacity)
        self._rev_limit = max(MIN_REV_LIMIT_RPM, float(rev_limit))

    def set_rev_limit(self, rpm: float) -> None:
        self._rev_limit = max(MIN_REV_LIMIT_RPM, float(rpm))
        self._rescale()

    def _scale(self) -> GaugeScale:
        return rev_scale(self._rev_limit)

    def _widest(self) -> str:
        return "8888" if self._scale().high < 10.0 else "88888"

    def _reading(self) -> tuple[str, float, int]:
        rpm = self._snap.get("view_rpm")
        text = format_rpm(rpm)
        if rpm is None or text == NO_VALUE:
            return (NO_VALUE, 0.0, 0)
        share = float(rpm) / self._rev_limit
        stage = (share >= RPM_CAUTION_FROM) + (share >= RPM_RED_FROM)
        return (text, float(self._live("view_rpm")) / 1000.0, stage)


class SpeedDialWindow(_DialWindow):
    """The speedometer. Past the end of its scale the figure still follows the car."""

    MODULE_ID = "speed_dial"
    TITLE = "LFS Live - speedometer"
    LEGEND = "km/h"

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = DEFAULT_OPACITY,
        full_scale_kmh: float = SPEED_SCALE_KMH,
    ) -> None:
        super().__init__(source, opacity=opacity)
        self._full_scale_kmh = max(50.0, float(full_scale_kmh))

    def set_full_scale_kmh(self, kmh: float) -> None:
        self._full_scale_kmh = max(50.0, float(kmh))
        self._rescale()

    def _scale(self) -> GaugeScale:
        return speed_scale(self._full_scale_kmh)

    def _reading(self) -> tuple[str, float, int]:
        text = format_speed_kmh(self._snap.get("view_speed_kmh"))
        return (text, 0.0 if text == NO_VALUE else float(self._live("view_speed_kmh")), 0)
