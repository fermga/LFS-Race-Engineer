"""Single-value overlay modules: fuel and speed."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPen

from ...i18n import tr, tr_noop
from ...theme import OVERLAY_CAPTION, OVERLAY_DRIVER, OVERLAY_INK, OVERLAY_LINE, OVERLAY_TEXT
from .._format import (
    NO_VALUE,
    format_fuel_laps,
    format_fuel_margin,
    format_fuel_pct,
    format_speed_kmh,
    fuel_laps_level,
    fuel_pct_level,
)
from ..live_data_source import snapshot_fuel_margin
from ._base import (
    PAD,
    _LabeledValueWindow,
    display_font,
    level_color,
)


class FuelPctWindow(_LabeledValueWindow):
    MODULE_ID = "fuel_pct"
    LABEL = tr_noop("FUEL")
    UNIT = "%"
    TEMPLATE = "888"
    DEFAULT_SIZE = (150, 84)

    def _value_text(self) -> str:
        return format_fuel_pct(self._snap.get("view_fuel_pct"))

    def _value_color(self) -> QColor:
        return level_color(fuel_pct_level(self._snap.get("view_fuel_pct")))

    def _paint_content(self, p: QPainter, view: tuple[str, int, str]) -> None:
        super()._paint_content(p, view)
        text, rgba, _note = view
        if text == NO_VALUE:
            return
        # Use the displayed percentage so the scale and number change together.
        fraction = min(1.0, max(0.0, float(text) / 100))
        px = self._px
        pad = px(PAD)
        strip = QRectF(pad, self.height() - px(12), self.width() - 2 * pad, px(5))
        p.fillRect(strip, self._inset())
        colour = QColor.fromRgba(rgba)
        filled = QRectF(strip)
        filled.setWidth(strip.width() * fraction)
        p.fillRect(filled, OVERLAY_DRIVER if colour == OVERLAY_TEXT else colour)
        p.setPen(QPen(OVERLAY_INK, max(1.0, px(2))))
        for quarter in (1, 2, 3):
            x = strip.left() + strip.width() * quarter / 4
            p.drawLine(QPointF(x, strip.top()), QPointF(x, strip.bottom()))


class FuelLapsRemainingWindow(_LabeledValueWindow):
    MODULE_ID = "fuel_laps"
    LABEL = tr_noop("RANGE (LAPS)")
    TEMPLATE = "88.8"
    DEFAULT_SIZE = (170, 84)

    def _value_text(self) -> str:
        return format_fuel_laps(self._snap.get("fuel_laps_remaining"))

    def _build_view(self) -> tuple[str, int, str]:
        margin = snapshot_fuel_margin(self._snap)
        level = fuel_laps_level(self._snap.get("fuel_laps_remaining"), margin)
        return self._value_text(), level_color(level).rgba(), format_fuel_margin(margin)

    def _paint_content(self, p: QPainter, view: tuple[str, int, str]) -> None:
        text, rgba, margin = view
        if not margin or text == NO_VALUE:
            super()._paint_content(p, (text, rgba, ""))
            return
        # Keep the amount in the tank visually distinct from the race forecast.
        px = self._px
        split = self.width() * 0.53
        p.setPen(QPen(OVERLAY_LINE, max(0.8, px(1))))
        p.drawLine(QPointF(split, px(8)), QPointF(split, self.height() - px(10)))
        for left, right, caption, value, pt, colour in (
            (0.0, split, tr(self.LABEL), text, 26, OVERLAY_TEXT),
            (split, self.width(), tr("AT FINISH"), margin, 21, QColor.fromRgba(rgba)),
        ):
            width = right - left - px(8)
            label = QRectF(left + px(4), px(6), width, px(16))
            area = QRectF(label.left(), label.bottom(), width, self.height() - px(30))
            font = self._caption_font()
            advance = QFontMetricsF(font).horizontalAdvance(caption)
            if advance > width:
                font.setStretch(max(1, int(100 * width / advance)))
            centre = int(Qt.AlignmentFlag.AlignCenter)
            self._draw_text(p, label, centre, caption, font, OVERLAY_CAPTION)
            self._draw_text(
                p, area, centre, value, display_font(self._font(pt), value, width), colour
            )


class SpeedWindow(_LabeledValueWindow):
    MODULE_ID = "speed"
    LABEL = tr_noop("SPEED")
    UNIT = "km/h"
    TEMPLATE = "888"
    DEFAULT_SIZE = (170, 84)

    def _value_text(self) -> str:
        return format_speed_kmh(self._snap.get("view_speed_kmh"))
