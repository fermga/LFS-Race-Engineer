"""Drivetrain overlay modules: gear and shift lights."""

from __future__ import annotations

from bisect import bisect_right
from itertools import pairwise

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QPainter,
    QPen,
)

from ...theme import (
    LAMP_ORANGE,
    OVERLAY_ABSENT,
    OVERLAY_CAUTION,
    OVERLAY_DRIVER,
    OVERLAY_INK,
    OVERLAY_LINE,
    OVERLAY_TEXT,
    SHIFT_LIGHTS,
)
from .._format import NO_VALUE, format_gear, format_rpm
from ..live_data_source import LiveDataSource
from ._base import (
    VALUE_PT,
    _LiveModuleWindow,
    fit_width,
)
from ._lamp import _FlashingWindow, paint_glow, paint_lamp

#: Share of the red line at which the yellow of the rev counter starts and
#: the blue shift lights come on, and at which its red does and the two lamps
#: at the end flash: with the red line at 8000 rpm, 6700 and 7600.
RPM_CAUTION_FROM = 0.84
RPM_RED_FROM = 0.95
#: The lowest red line that can be set.
MIN_REDLINE_RPM = 2000.0
#: Where each colour of the shift lights starts, and where the row is full.
#: After a change of gear the revs seldom fall below the first.
_COLOURS_FROM = (0.60, 0.72, RPM_CAUTION_FROM, RPM_RED_FROM)
LAMPS_PER_COLOUR = 5
#: Where each lamp of the row comes on, and the red line.
_LAMP_STEPS = (
    *(
        start + (end - start) * n / LAMPS_PER_COLOUR
        for start, end in pairwise(_COLOURS_FROM)
        for n in range(LAMPS_PER_COLOUR)
    ),
    1.0,
)
END_LAMPS = 2


class GearWindow(_LiveModuleWindow):
    """Big gear digit (no label)."""

    MODULE_ID = "gear"

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=(110, 130),
            title="LFS Live - gear",
            opacity=opacity,
        )

    def _build_view(self) -> str:
        return format_gear(self._snap.get("view_gear"))

    def _paint_content(self, p: QPainter, view: str) -> None:
        absent = view == NO_VALUE
        font = self._font(46.0 if absent else 72.0)
        colour = OVERLAY_ABSENT if absent else OVERLAY_TEXT
        if view == "N":
            colour = OVERLAY_DRIVER
        elif view == "R":
            colour = OVERLAY_CAUTION
        self._draw_text(
            p,
            QRectF(self.rect()).translated(0, self._px(4.0)),
            int(Qt.AlignmentFlag.AlignCenter),
            view,
            fit_width(font, view, self.width() - self._px(12.0)),
            colour,
        )


class RpmWindow(_FlashingWindow):
    """The revs as the shift lights on the wheel of a single-seater, and as a number.

    Fifteen lamps in a row light up one by one as the revs rise: five
    green, five red and five blue. Two orange ones at the end are the red
    of the rev counter: they flash when it is time to change up. At the
    red line the fifteen turn blue. The number of lamps says the same as
    their colour.
    """

    MODULE_ID = "rpm"

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = 0.85,
        redline: float = 8000.0,
    ) -> None:
        super().__init__(
            source,
            size=(260, 84),
            title="LFS Live - rpm",
            opacity=opacity,
        )
        self._redline = max(MIN_REDLINE_RPM, float(redline))

    def set_rpm_redline(self, rpm: float) -> None:
        self._redline = max(MIN_REDLINE_RPM, float(rpm))
        self._keep_the_beat()
        self._invalidate()

    def _share(self) -> float:
        """The revs as a share of the red line; 0 without a reading."""
        rpm = self._snap.get("view_rpm")
        if rpm is None or format_rpm(rpm) == NO_VALUE:
            return 0.0
        return float(rpm) / self._redline

    def _flashing(self) -> bool:
        return self._share() >= RPM_RED_FROM

    def _build_view(self) -> tuple[str, int, bool]:
        """(readout, lamps lit in the row, those at the end lit).

        One lamp more than the row has: the red line.
        """
        lit = bisect_right(_LAMP_STEPS, self._share())
        return (format_rpm(self._snap.get("view_rpm")), lit, self._flash_lit())

    def _paint_content(self, p: QPainter, view: tuple[str, int, bool]) -> None:
        text, lit, end = view
        px = self._px
        strip = QRectF(px(8.0), px(9.0), self.width() - 2.0 * px(8.0), px(24.0))
        p.setPen(QPen(OVERLAY_LINE, max(1.0, px(1.0))))
        p.setBrush(OVERLAY_INK)
        p.drawRoundedRect(strip, strip.height() / 2.0, strip.height() / 2.0)
        count = len(SHIFT_LIGHTS) * LAMPS_PER_COLOUR
        row = [
            (SHIFT_LIGHTS[-1 if lit > count else n // LAMPS_PER_COLOUR], n < lit)
            for n in range(count)
        ]
        row += [(LAMP_ORANGE, end)] * END_LAMPS
        gap = px(5.0)  # before the lamps at the end
        pitch = (strip.width() - px(6.0) - gap) / len(row)
        lamps = [
            (
                QPointF(
                    strip.left() + px(3.0) + pitch * (n + 0.5) + (gap if n >= count else 0.0),
                    strip.center().y(),
                ),
                colour,
                on,
            )
            for n, (colour, on) in enumerate(row)
        ]
        for at, colour, on in lamps:
            if on:
                paint_glow(p, at, px(6.2), colour)
        for at, colour, on in lamps:
            paint_lamp(p, at, px(6.2), colour, on)
        self._draw_value(
            p,
            QRectF(0.0, strip.bottom(), self.width(), self.height() - strip.bottom() - px(3.0)),
            text,
            unit="rpm",
            template="88888",
            colour=OVERLAY_TEXT,
            base_pt=VALUE_PT,
        )
