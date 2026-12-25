"""Single-value overlay modules: fuel and speed."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPen

from ...i18n import tr_noop
from ...theme import (
    OVERLAY_ABSENT,
    OVERLAY_CAPTION,
    OVERLAY_DRIVER,
    OVERLAY_INK,
    OVERLAY_TEXT,
)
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
    NOTE_PT,
    PAD,
    VALUE_PT,
    _LabeledValueWindow,
    level_color,
)
from ._symbols import sign_back, sign_path


class _FuelWindow(_LabeledValueWindow):
    """Figures beside a fuel pump, which says what they are without a word."""

    def _paint_pump(self, p: QPainter, box: QRectF, colour: QColor) -> None:
        pump = sign_path("pump", box)
        if self._edged():
            p.strokePath(pump, QPen(OVERLAY_INK, max(2.0, self._px(2.4))))
        p.fillPath(pump, colour)

    def _paint_flag(self, p: QPainter, box: QRectF) -> None:
        light, cloth = sign_path("chequered", box), sign_back("chequered", box)
        if self._edged():
            edge = QPen(OVERLAY_INK, max(2.0, self._px(2.4)))
            p.strokePath(light, edge)
            p.strokePath(cloth, edge)
        else:
            p.strokePath(cloth, QPen(OVERLAY_CAPTION, max(1.0, self._px(0.8))))
        p.fillPath(cloth, OVERLAY_INK)
        p.fillPath(light, OVERLAY_TEXT)


class FuelPctWindow(_FuelWindow):
    MODULE_ID = "fuel_pct"
    TITLE = "LFS Live - FUEL"
    UNIT = "%"
    TEMPLATE = "88"
    DEFAULT_SIZE = (150, 84)

    def _value_text(self) -> str:
        return format_fuel_pct(self._snap.get("view_fuel_pct"))

    def _value_color(self) -> QColor:
        return level_color(fuel_pct_level(self._snap.get("view_fuel_pct")))

    def _paint_content(self, p: QPainter, view: tuple[str, int, str]) -> None:
        text, rgba, _note = view
        colour = QColor.fromRgba(rgba)
        absent = text == NO_VALUE
        px = self._px
        height = self.height() - px(20)
        pump = QRectF(px(16), height / 2 - px(13), px(28), px(34))
        self._paint_pump(p, pump, OVERLAY_ABSENT if absent else colour)
        self._draw_value(
            p,
            QRectF(px(46), px(4), self.width() - px(52), height),
            text,
            unit=self.UNIT,
            template=self.TEMPLATE,
            colour=colour,
            base_pt=VALUE_PT + 3,
            unit_pt=NOTE_PT + 2,
        )
        if absent:
            return
        # Use the displayed percentage so the scale and number change together.
        fraction = min(1.0, max(0.0, float(text) / 100))
        pad = px(PAD)
        strip = QRectF(pad, self.height() - px(12), self.width() - 2 * pad, px(5))
        p.fillRect(strip, self._inset())
        filled = QRectF(strip)
        filled.setWidth(strip.width() * fraction)
        p.fillRect(filled, OVERLAY_DRIVER if colour == OVERLAY_TEXT else colour)
        p.setPen(QPen(OVERLAY_INK, max(1.0, px(2))))
        for quarter in (1, 2, 3):
            x = strip.left() + strip.width() * quarter / 4
            p.drawLine(QPointF(x, strip.top()), QPointF(x, strip.bottom()))


class FuelLapsRemainingWindow(_FuelWindow):
    """The laps in the tank and, in a race, those over at the chequered flag."""

    MODULE_ID = "fuel_laps"
    TITLE = "LFS Live - RANGE (LAPS)"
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
        px = self._px
        colour = QColor.fromRgba(rgba)
        absent = text == NO_VALUE
        if absent or not margin:
            pump = QRectF(px(18), self.height() / 2 - px(19), px(32), px(38))
            self._paint_pump(p, pump, OVERLAY_ABSENT if absent else colour)
            self._draw_value(
                p,
                QRectF(px(52), 0, self.width() - px(58), self.height()),
                text,
                unit="",
                template=self.TEMPLATE,
                colour=colour,
                base_pt=VALUE_PT + 3,
                clock=True,
            )
            return
        # One under the other, as the game writes its own: the amount in the
        # tank is a fact, and the colour goes to what is left at the finish.
        height = (self.height() - px(10)) / 2
        for row, value, tone in ((0, text, OVERLAY_TEXT), (1, margin, colour)):
            top = px(5) + row * height
            sign = QRectF(px(22), top + height / 2 - px(14), px(28), px(28))
            if row:
                self._paint_flag(p, sign)
            else:
                self._paint_pump(p, sign, tone)
            self._draw_value(
                p,
                QRectF(px(56), top, self.width() - px(68), height),
                value,
                unit="",
                template="+88.8",
                colour=tone,
                base_pt=VALUE_PT - 5,
                clock=True,
            )


class SpeedWindow(_LabeledValueWindow):
    MODULE_ID = "speed"
    LABEL = tr_noop("SPEED")
    UNIT = "km/h"
    TEMPLATE = "888"
    DEFAULT_SIZE = (170, 84)

    def _value_text(self) -> str:
        return format_speed_kmh(self._snap.get("view_speed_kmh"))
