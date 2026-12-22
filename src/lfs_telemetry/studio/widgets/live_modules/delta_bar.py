"""Centred bars against the personal best: time delta and speed delta."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPen,
    QPolygonF,
)

from ...i18n import tr
from ...theme import (
    OVERLAY_BAD,
    OVERLAY_CAPTION,
    OVERLAY_GOOD,
    OVERLAY_INK,
    OVERLAY_LINE,
    OVERLAY_TEXT,
)
from .._format import MINUS, delta_gain, format_delta_ms, format_speed_delta_kmh
from ..live_data_source import LiveDataSource
from ._base import (
    CAPTION_PT,
    _LiveModuleWindow,
)

#: Default size of the two bars. As high as the windows that show one value,
#: and long enough for its shape to fit over the gear in the headset: the VR
#: mirror gives each module a width, and the height follows from this shape.
BAR_SIZE = (390, 84)

# readout, is it a gain (None: no difference, or no data), bar fill from -1
# (left) to +1 (right), is the value beyond the end of the bar
_BarView = tuple[str, bool | None, float, bool]


class _CenteredBarWindow(_LiveModuleWindow):
    """A bar that grows from its centre mark: green for a gain, red for a loss.

    The number is above the bar and says the same as the bar, in sign and
    in colour; the two ends of the scale are written over the ends of the
    bar, and a value beyond them shows an arrowhead at that end.

    The speed bar smooths short fluctuations. The time bar tracks the
    same millisecond reading as the session panel, including sign changes.
    """

    #: Snapshot key of the value.
    KEY = ""
    #: Sign of a gain: -1 when a smaller value is better (time), +1 when a
    #: larger one is (speed). A gain is drawn green. The bar always grows
    #: to the right for a positive value and to the left for a negative one.
    GAIN_SIGN = 1
    #: Unit written beside the value, and the widest text the value takes.
    UNIT = ""
    TEMPLATE = "+8.8"
    # 10 Hz source → alpha 0.25 ≈ 400 ms time constant.
    _DELTA_ALPHA = 0.25
    _MIN_FILL_PX = 0.0

    def __init__(
        self,
        source: LiveDataSource,
        *,
        size: tuple[int, int],
        title: str,
        opacity: float,
        full_scale: float,
    ) -> None:
        super().__init__(source, size=size, title=title, opacity=opacity)
        self._full_scale = float(full_scale)
        self._delta_smoothed: float | None = None

    def _ingest(self, snap: dict[str, Any]) -> None:
        raw = snap.get(self.KEY)
        if raw is None:
            # Reset so we don't carry a stale trend across laps/sessions.
            self._delta_smoothed = None
        else:
            x = float(raw)
            if self._delta_smoothed is None or self._DELTA_ALPHA == 1:
                self._delta_smoothed = x
            else:
                a = self._DELTA_ALPHA
                self._delta_smoothed = self._delta_smoothed + a * (x - self._delta_smoothed)

    def _caption(self) -> str:
        """Caption of the window."""
        raise NotImplementedError

    def _readout(self, value: float | None) -> str:
        """Text of the smoothed value (``None`` = no data)."""
        raise NotImplementedError

    def _gain(self, value: float) -> bool | None:
        """Is the value, as it is read, a gain? ``None`` when it reads as zero."""
        raise NotImplementedError

    def _display_scale(self) -> float:
        """One side of the scale in the unit of the readout."""
        return self._full_scale

    def _scale_end(self) -> str:
        """The full scale as written at either end of the bar, without a sign."""
        return f"{self._display_scale():g}"

    def _build_view(self) -> _BarView:
        delta = self._delta_smoothed
        if delta is None:
            return (self._readout(None), None, 0.0, False)
        frac = max(-1.0, min(1.0, delta / self._full_scale))
        return (
            self._readout(delta),
            self._gain(delta),
            round(frac, 4),
            abs(delta) > self._full_scale,
        )

    def _paint_content(self, p: QPainter, view: _BarView) -> None:
        text, gain, frac, over = view
        if gain is None:
            colour = QColor(OVERLAY_TEXT)
        else:
            colour = QColor(OVERLAY_GOOD if gain else OVERLAY_BAD)
        end = self._scale_end()
        bar = self._paint_bar_window(
            p,
            caption=self._caption(),
            value=text,
            unit=self.UNIT,
            template=self.TEMPLATE,
            colour=colour,
            low=f"{MINUS}{end}",
            high=f"+{end}",
        )
        cx = bar.center().x()
        if frac != 0.0:
            half_w = bar.width() / 2.0
            width = abs(frac) * half_w
            if gain is not None and self._MIN_FILL_PX:
                # Leave a visible edge beyond the centre stroke even when
                # a small lead or deficit spans less than one pixel.
                width = max(width, self._px(self._MIN_FILL_PX))
            left = cx - width if frac < 0 else cx
            fill = QRectF(left, bar.top(), width, bar.height())
            # The side of the bar says gain or loss, like the number.
            p.setBrush(QColor(OVERLAY_GOOD if frac * self.GAIN_SIGN > 0 else OVERLAY_BAD))
            p.setPen(Qt.PenStyle.NoPen)
            radius = self._px(3.0)
            p.drawRoundedRect(fill, radius, radius)
            if over:
                self._paint_arrowhead(p, bar, to_the_right=frac > 0)
        self._paint_scale(p, bar, frac)
        # The centre of the scale: no difference.
        reach = self._px(3.0)
        top, bottom = QPointF(cx, bar.top() - reach), QPointF(cx, bar.bottom() + reach)
        # A translucent edge keeps the marker clear on bright fills without
        # hiding the narrow strip of colour of a very small difference.
        edge = QColor(OVERLAY_INK)
        edge.setAlphaF(0.5)
        p.setPen(QPen(edge, max(2.5, self._px(4))))
        p.drawLine(top, bottom)
        p.setPen(QPen(OVERLAY_TEXT, max(1.5, self._px(2))))
        p.drawLine(top, bottom)

    def _paint_scale(self, p: QPainter, bar: QRectF, frac: float) -> None:
        """Show the halfway values and quarter ticks on both sides of zero."""
        half_w = bar.width() / 2
        centre = bar.center().x()
        halfway = f"{self._display_scale() / 2:g}"
        font = self._font(CAPTION_PT - 1, QFont.Weight.DemiBold)
        for side, sign in ((-1, MINUS), (1, "+")):
            x = centre + side * half_w / 2
            mark = QRectF(x - half_w / 4, bar.top() - self._px(15), half_w / 2, self._px(14))
            self._draw_text(
                p, mark, int(Qt.AlignmentFlag.AlignCenter), sign + halfway, font, OVERLAY_CAPTION
            )
            for step in (0.25, 0.5, 0.75):
                x = centre + side * half_w * step
                tick = self._px(7 if step == 0.5 else 4)
                ink = OVERLAY_INK if side * frac >= step else OVERLAY_LINE
                p.setPen(QPen(ink, max(1.0, self._px(1))))
                p.drawLine(QPointF(x, bar.top()), QPointF(x, bar.top() + tick))

    def _paint_arrowhead(self, p: QPainter, bar: QRectF, *, to_the_right: bool) -> None:
        """The value goes on beyond this end of the bar."""
        size = bar.height() * 0.34
        width = bar.height() * 0.55
        cy = bar.center().y()
        tip = bar.right() - size * 0.6 if to_the_right else bar.left() + size * 0.6
        base = tip - width if to_the_right else tip + width
        points = [QPointF(tip, cy), QPointF(base, cy - size), QPointF(base, cy + size)]
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(OVERLAY_INK)
        p.drawPolygon(QPolygonF(points))


class DeltaBarWindow(_CenteredBarWindow):
    """Time against the personal best at this point of the track.

    Shows ``delta_vs_best_ms`` in seconds: negative (ahead of the best
    lap) grows to the left in green, positive to the right in red.
    """

    MODULE_ID = "delta"
    KEY = "delta_vs_best_ms"
    GAIN_SIGN = -1
    UNIT = "s"
    TEMPLATE = "+8.888"
    _DELTA_ALPHA = 1.0
    _MIN_FILL_PX = 5.0

    def __init__(
        self,
        source: LiveDataSource,
        *,
        full_scale_ms: int = 2000,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=BAR_SIZE,
            title="LFS Live - delta",
            opacity=opacity,
            full_scale=max(100, int(full_scale_ms)),
        )

    def set_full_scale_ms(self, ms: int) -> None:
        self._full_scale = float(max(100, int(ms)))
        self._invalidate()

    def _caption(self) -> str:
        return "DELTA"

    def _readout(self, value: float | None) -> str:
        return format_delta_ms(value)

    def _gain(self, value: float) -> bool | None:
        return delta_gain(value)

    def _display_scale(self) -> float:
        return self._full_scale / 1000.0


class SpeedDeltaBarWindow(_CenteredBarWindow):
    """Speed delta vs PB at the same track node (km/h, bar).

    Companion to :class:`DeltaBarWindow`: instead of comparing time,
    it compares the **speed** you are carrying right now against the
    speed you carried through the same point of the circuit on your
    PB lap. Detect&Monitor exposes a similar gauge; it complements
    the time delta because you can be losing time (positive time
    delta) while still being faster locally (positive speed delta)
    -- typical signature of a different line / wider entry that pays
    off later.

    Positive = faster than PB here (green, to the right). Negative =
    slower (red, to the left). Reads ``speed_delta_kmh_vs_best``.
    """

    MODULE_ID = "speed_delta"
    KEY = "speed_delta_kmh_vs_best"
    GAIN_SIGN = 1
    UNIT = "km/h"
    TEMPLATE = "+88"

    def __init__(
        self,
        source: LiveDataSource,
        *,
        full_scale_kmh: float = 20.0,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=BAR_SIZE,
            title="LFS Live - speed delta",
            opacity=opacity,
            full_scale=max(1.0, float(full_scale_kmh)),
        )

    def _caption(self) -> str:
        return tr("SPEED DELTA")

    def _readout(self, value: float | None) -> str:
        return format_speed_delta_kmh(value)

    def _gain(self, value: float) -> bool | None:
        shown = round(value)
        return None if shown == 0 else shown > 0
