"""This lap against the best one, in time and in speed: as lamps and on a dial.

Nothing is lit and the needle is upright while there is no difference. To the
left is less than on the best lap and to the right more, and the colour says
which of the two is the gain: less time, but more speed.
"""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPainterPath

from ....signs import (
    DELTA_LAMP_LEAST,
    DELTA_LAMPS,
    DELTA_SCALE_MS,
    GAUGE,
    SPEED_DELTA_SCALE_KMH,
    GaugeScale,
    difference_scale,
)
from ...theme import (
    OVERLAY_BAD,
    OVERLAY_CAPTION,
    OVERLAY_GOOD,
    OVERLAY_TEXT,
    SHIFT_LIGHTS,
)
from .._format import NO_VALUE, delta_gain, format_delta_ms, format_speed_delta_kmh
from ..live_data_source import LiveDataSource
from ._base import CAPTION_PT, DEFAULT_OPACITY, VALUE_PT, _LiveModuleWindow
from ._glide import MOST_S, Glide
from ._lamp import paint_row
from ._symbols import paint_sign
from .dials import _DialWindow

_GREEN, _RED = SHIFT_LIGHTS[:2]

#: The size of the row of lamps: that of the shift lights, its twin.
_ROW_SIZE = (260, 84)


class _Difference(_LiveModuleWindow):
    """A reading against the personal best at this point of the track.

    The speed smooths short fluctuations. The time follows the same
    millisecond reading as the session panel, including sign changes.
    """

    TITLE = ""
    #: Snapshot key of the value.
    KEY = ""
    #: Sign of a gain: -1 when a smaller value is better (time), +1 when a
    #: larger one is (speed).
    GAIN_SIGN = 1
    #: Unit written beside the value, and the widest text the value takes.
    UNIT = ""
    TEMPLATE = ""
    #: The sign that says what is compared.
    SIGN = ""
    # 10 Hz source → alpha 0.25 ≈ 400 ms time constant.
    SMOOTHING = 0.25

    _delta: float | None = None
    _full_scale = 1.0

    def _ingest(self, snap: dict[str, Any]) -> None:
        raw = snap.get(self.KEY)
        if raw is None:
            # Reset so we don't carry a stale trend across laps/sessions.
            self._delta = None
        elif self._delta is None or self.SMOOTHING == 1.0:
            self._delta = float(raw)
        else:
            self._delta += self.SMOOTHING * (float(raw) - self._delta)

    def _readout(self, value: float) -> str:
        """Text of the value."""
        raise NotImplementedError

    def _gain(self, value: float) -> bool | None:
        """Is the value, as it is read, a gain? ``None`` when it reads as zero."""
        raise NotImplementedError

    def _unit_scale(self) -> float:
        """One side of the scale in the unit of the readout."""
        return self._full_scale

    def _rescale(self) -> None:
        """The scale has changed."""
        self._invalidate()

    def _tone(self, gain: bool | None) -> QColor:
        if gain is None:
            return OVERLAY_TEXT
        return OVERLAY_GOOD if gain else OVERLAY_BAD


class _TimeDifference(_Difference):
    """``delta_vs_best_ms`` in seconds: negative while ahead of the best lap."""

    KEY = "delta_vs_best_ms"
    GAIN_SIGN = -1
    UNIT = "s"
    TEMPLATE = "+8.888"
    SIGN = "stopwatch"
    SMOOTHING = 1.0

    _full_scale = float(DELTA_SCALE_MS)

    def set_full_scale_ms(self, ms: int) -> None:
        self._full_scale = float(max(100, int(ms)))
        self._rescale()

    def _readout(self, value: float) -> str:
        return format_delta_ms(value)

    def _gain(self, value: float) -> bool | None:
        return delta_gain(value)

    def _unit_scale(self) -> float:
        return self._full_scale / 1000.0


class _SpeedDifference(_Difference):
    """``speed_delta_kmh_vs_best``: the speed now against the one of the best lap here.

    It complements the time: you can be losing time while you are already
    faster at this point, the typical signature of a different line or a wider
    entry that pays off later.
    """

    KEY = "speed_delta_kmh_vs_best"
    GAIN_SIGN = 1
    UNIT = "km/h"
    TEMPLATE = "+88"
    SIGN = "speedometer"

    _full_scale = SPEED_DELTA_SCALE_KMH

    def _readout(self, value: float) -> str:
        return format_speed_delta_kmh(value)

    def _gain(self, value: float) -> bool | None:
        shown = round(value)
        return None if shown == 0 else shown > 0


# readout, is it a gain (None: no difference, or no data), lamps lit: to the
# left if it is negative
_RowView = tuple[str, bool | None, float]


class _RowWindow(_Difference):
    """Lamps that light up from the middle outwards, like the shift lights.

    The last one shines in part, so that the row does not move in steps. A
    value beyond the scale has all those of its side lit. The number below
    says the same, in sign and in colour.
    """

    def __init__(self, source: LiveDataSource, *, opacity: float = DEFAULT_OPACITY) -> None:
        super().__init__(source, size=_ROW_SIZE, title=self.TITLE, opacity=opacity)
        self._lit = Glide(MOST_S)

    def _moving(self) -> bool:
        return self._delta is not None

    def _in_motion(self, view: _RowView) -> _RowView:
        return (*view[:2], round(self._lit.to(view[2], self._source.moment), 1))

    def _build_view(self) -> _RowView:
        delta = self._delta
        if delta is None:
            return (NO_VALUE, None, 0.0)
        text, gain = self._readout(delta), self._gain(delta)
        if gain is None:
            return (text, None, 0.0)
        lit = round(abs(delta) / self._full_scale * DELTA_LAMPS, 1)
        lit = min(float(DELTA_LAMPS), max(DELTA_LAMP_LEAST, lit))
        return (text, gain, math.copysign(lit, delta))

    def _lamp_x(self, strip: QRectF, side: int, n: int) -> float:
        """Where lamp *n* of a side is, counted from the middle."""
        clear = self._px(4.0)  # of the mark in the middle
        pitch = (strip.width() / 2.0 - self._px(3.0) - clear) / DELTA_LAMPS
        return strip.center().x() + side * (clear + pitch * (n + 0.5))

    def _strip(self) -> QRectF:
        px = self._px
        return QRectF(px(8.0), px(9.0), self.width() - 2.0 * px(8.0), px(24.0))

    def _paint_content(self, p: QPainter, view: _RowView) -> None:
        text, gain, lit = view
        px = self._px
        strip = self._strip()
        paint_row(
            p,
            strip,
            self._unit(),
            [
                (
                    self._lamp_x(strip, side, n),
                    _GREEN if side == self.GAIN_SIGN else _RED,
                    max(0.0, min(1.0, side * lit - n)),
                )
                for side in (-1, 1)
                for n in range(DELTA_LAMPS)
            ],
        )
        p.fillRect(
            QRectF(strip.center().x() - px(1.0), strip.top() + px(3.0), px(2.0), px(18.0)),
            OVERLAY_TEXT,
        )
        area = QRectF(0.0, strip.bottom(), self.width(), self.height() - strip.bottom() - px(3.0))
        paint_sign(
            p,
            self.SIGN,
            QRectF(px(15.0), area.center().y() - px(11.0), px(22.0), px(22.0)),
            OVERLAY_CAPTION,
            edge=max(2.0, px(2.4)) if self._edged() else 0.0,
        )
        self._draw_value(
            p,
            area.adjusted(px(40.0), 0.0, -px(40.0), 0.0),
            text,
            unit=self.UNIT,
            template=self.TEMPLATE,
            colour=self._tone(gain),
            base_pt=VALUE_PT,
        )


class _MiddleDialWindow(_DialWindow, _Difference):
    """Half a dial, with a needle that is upright while there is no difference."""

    SIZE = (196, 98 + int(GAUGE.half_foot))
    SWEEP_DEG = GAUGE.half_sweep
    NEEDLE_FROM = GAUGE.half_needle_from
    DAMPING_S = MOST_S

    def _middle(self) -> QPointF:
        """Low in the window: the figure is the only thing under it."""
        above, below = self._px(98.0), self._px(GAUGE.half_foot)
        return QPointF(self.width() / 2.0, (self.height() + above - below) / 2.0)

    def _outline(self, reach: float) -> QPainterPath:
        middle, corner = self._middle(), self._px(7.0)
        left, right = middle.x() - reach, middle.x() + reach
        foot = middle.y() + reach - self._px(98.0 - GAUGE.half_foot)
        outline = QPainterPath(QPointF(left, middle.y()))
        outline.arcTo(QRectF(left, middle.y() - reach, 2.0 * reach, 2.0 * reach), 180.0, -180.0)
        outline.lineTo(right, foot - corner)
        outline.quadTo(right, foot, right - corner, foot)
        outline.lineTo(left + corner, foot)
        outline.quadTo(left, foot, left, foot - corner)
        outline.closeSubpath()
        return outline

    def _scale(self) -> GaugeScale:
        return difference_scale(self._unit_scale(), less_is_better=self.GAIN_SIGN < 0)

    def _tick_colour(self, value: float, major: bool) -> QColor:
        return OVERLAY_TEXT if major else OVERLAY_CAPTION

    def _reading(self) -> tuple[str, float, int]:
        """The stage is 1 for a gain and 2 for a loss."""
        delta = self._delta
        if delta is None:
            return (NO_VALUE, 0.0, 0)
        gain = self._gain(delta)
        share = delta / self._full_scale if gain is not None else 0.0
        return (
            self._readout(delta),
            share * self._unit_scale(),
            (gain is not None) + (gain is False),
        )

    def _paint_figure(self, p: QPainter, text: str, stage: int) -> None:
        px, middle = self._px, self._middle()
        self._draw_value(
            p,
            QRectF(middle.x() - px(60.0), middle.y() - px(12.0), px(120.0), px(30.0)),
            text,
            unit=self.UNIT,
            template=self.TEMPLATE,
            colour=self._tone((None, True, False)[stage]),
            base_pt=17.0,
            unit_pt=CAPTION_PT,
        )


class DeltaLightsWindow(_RowWindow, _TimeDifference):
    MODULE_ID = "delta"
    TITLE = "LFS Live - delta"


class SpeedDeltaLightsWindow(_RowWindow, _SpeedDifference):
    MODULE_ID = "speed_delta"
    TITLE = "LFS Live - speed delta"


class DeltaDialWindow(_MiddleDialWindow, _TimeDifference):
    MODULE_ID = "delta_dial"
    TITLE = "LFS Live - delta dial"


class SpeedDeltaDialWindow(_MiddleDialWindow, _SpeedDifference):
    MODULE_ID = "speed_delta_dial"
    TITLE = "LFS Live - speed delta dial"
