"""Single-value overlay modules: position, fuel and speed."""

from __future__ import annotations

from PySide6.QtGui import (
    QColor,
)

from .._format import (
    format_fuel_laps,
    format_fuel_pct,
    format_position,
    format_speed_kmh,
    fuel_laps_level,
    fuel_pct_level,
)
from ._base import (
    _LabeledValueWindow,
    level_color,
)


class PositionWindow(_LabeledValueWindow):
    LABEL = "POS"
    DEFAULT_SIZE = (110, 90)

    def _value_text(self) -> str:
        return format_position(self._snap.get("view_position"))


class FuelPctWindow(_LabeledValueWindow):
    MODULE_ID = "fuel_pct"
    LABEL = "FUEL"
    DEFAULT_SIZE = (140, 80)

    def _value_text(self) -> str:
        return format_fuel_pct(self._snap.get("view_fuel_pct"))

    def _value_color(self) -> QColor:
        return level_color(fuel_pct_level(self._snap.get("view_fuel_pct")))


class FuelLapsRemainingWindow(_LabeledValueWindow):
    MODULE_ID = "fuel_laps"
    LABEL = "LAPS LEFT"
    DEFAULT_SIZE = (170, 80)

    def _value_text(self) -> str:
        return format_fuel_laps(self._snap.get("fuel_laps_remaining"))

    def _value_color(self) -> QColor:
        return level_color(fuel_laps_level(self._snap.get("fuel_laps_remaining")))


class SpeedWindow(_LabeledValueWindow):
    MODULE_ID = "speed"
    LABEL = "SPEED"
    DEFAULT_SIZE = (160, 80)

    def _value_text(self) -> str:
        return format_speed_kmh(self._snap.get("view_speed_kmh"))
