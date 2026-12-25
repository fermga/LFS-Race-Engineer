"""Drivetrain overlay modules: gear and RPM bar."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QLinearGradient,
    QPainter,
    QPen,
)

from ...theme import (
    OVERLAY_ABSENT,
    OVERLAY_BAD,
    OVERLAY_CARD,
    OVERLAY_CAUTION,
    OVERLAY_DRIVER,
    OVERLAY_GOOD,
    OVERLAY_INK,
    OVERLAY_TEXT,
)
from .._format import NO_VALUE, format_gear, format_rpm
from ..live_data_source import LiveDataSource
from ._base import (
    _LiveModuleWindow,
    fit_width,
)

#: Share of the red line at which the bar turns from green to yellow, and
#: at which it is red: with the red line at 8000 rpm, yellow from 6700 and
#: red from 7600, wherever the needle is.
RPM_CAUTION_FROM = 0.84
RPM_RED_FROM = 0.95
#: The lowest red line that can be set.
MIN_REDLINE_RPM = 2000.0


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


class RpmWindow(_LiveModuleWindow):
    """The revs as a bar that ends at the red line, and as a number.

    The colour of the bar goes by the place on the bar, not by how full
    it is: green, yellow near the red line and red at it. (It used to be
    one gradient stretched over the filled part, so an engine at idle
    showed a short bar that was already red at its tip.) The red zone is
    tinted on the empty track too, and a mark every 1000 rpm gives the
    scale.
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
        self._invalidate()

    def _build_view(self) -> tuple[str, float, str]:
        """(readout, fraction of the red line, the red line as written)."""
        end = format_rpm(self._redline)
        rpm = self._snap.get("view_rpm")
        if isinstance(rpm, bool) or not isinstance(rpm, int | float):
            return (NO_VALUE, 0.0, end)
        frac = max(0.0, min(1.0, float(rpm) / self._redline))
        return (format_rpm(rpm), frac, end)

    def _paint_content(self, p: QPainter, view: tuple[str, float, str]) -> None:
        text, frac, end = view
        # Use the bar's existing two thresholds. Arrow count keeps the
        # stages distinguishable even when the colour is hard to see.
        warning = frac >= RPM_CAUTION_FROM
        high = frac >= RPM_RED_FROM
        tone = OVERLAY_BAD if high else OVERLAY_CAUTION
        bar = self._paint_bar_window(
            p,
            caption="RPM",
            value=text,
            unit="",
            template="88888",
            colour=tone if warning else OVERLAY_TEXT,
            low="0",
            high=end,
        )
        if warning:
            lamp = QRectF(bar.right() - self._px(35), self._px(7), self._px(35), self._px(25))
            p.setBrush(tone)
            p.setPen(QPen(OVERLAY_INK, max(1.0, self._px(1))))
            p.drawRoundedRect(lamp, self._px(5), self._px(5))
            pen = QPen(OVERLAY_INK, self._px(2.6))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            for offset in (-3.5, 3.5) if high else (0.0,):
                peak = lamp.center() + QPointF(0, self._px(offset - 2.5))
                for sign in (-1, 1):
                    p.drawLine(peak, peak + QPointF(self._px(sign * 8), self._px(5)))
        radius = self._px(3.0)
        p.setPen(Qt.PenStyle.NoPen)
        # Where the red zone is, also while the bar is short of it.
        zone = QColor(OVERLAY_BAD)
        zone.setAlphaF(0.30)
        red_from = bar.left() + bar.width() * RPM_RED_FROM
        p.setBrush(zone)
        p.drawRoundedRect(
            QRectF(red_from, bar.top(), bar.right() - red_from, bar.height()), radius, radius
        )
        if frac > 0.0:
            colours = QLinearGradient(bar.left(), 0.0, bar.right(), 0.0)
            colours.setColorAt(0.0, OVERLAY_GOOD)
            colours.setColorAt(RPM_CAUTION_FROM - 0.03, OVERLAY_GOOD)
            colours.setColorAt(RPM_CAUTION_FROM, OVERLAY_CAUTION)
            colours.setColorAt(RPM_RED_FROM - 0.03, OVERLAY_CAUTION)
            colours.setColorAt(RPM_RED_FROM, OVERLAY_BAD)
            colours.setColorAt(1.0, OVERLAY_BAD)
            p.setBrush(QBrush(colours))
            p.drawRoundedRect(
                QRectF(bar.left(), bar.top(), bar.width() * frac, bar.height()), radius, radius
            )
        # A mark every 1000 rpm.
        p.setPen(QPen(OVERLAY_CARD, max(1.0, self._px(1.5))))
        thousands = int(self._redline // 1000)
        for k in range(1, thousands + 1):
            x = bar.left() + bar.width() * (k * 1000.0 / self._redline)
            if x < bar.right() - radius:
                p.drawLine(QPointF(x, bar.top()), QPointF(x, bar.bottom()))
