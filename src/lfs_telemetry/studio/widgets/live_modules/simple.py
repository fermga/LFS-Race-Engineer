"""Single-value overlay modules: fuel and speed."""

from __future__ import annotations

from PySide6.QtGui import (
    QColor,
)

from ...i18n import tr_noop
from .._format import (
    format_fuel_laps,
    format_fuel_margin,
    format_fuel_pct,
    format_speed_kmh,
    fuel_laps_level,
    fuel_pct_level,
)
from ._base import (
    _LabeledValueWindow,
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


class FuelLapsRemainingWindow(_LabeledValueWindow):
    MODULE_ID = "fuel_laps"
    LABEL = tr_noop("LAPS LEFT")
    TEMPLATE = "88.8"
    DEFAULT_SIZE = (170, 84)

    def _value_text(self) -> str:
        return format_fuel_laps(self._snap.get("fuel_laps_remaining"))

    def _note_text(self) -> str:
        # In a race over a number of laps: the laps of fuel over at the flag.
        return format_fuel_margin(self._snap.get("fuel_margin_laps"))

    def _value_color(self) -> QColor:
        return level_color(
            fuel_laps_level(
                self._snap.get("fuel_laps_remaining"), self._snap.get("fuel_margin_laps")
            )
        )


class SpeedWindow(_LabeledValueWindow):
    MODULE_ID = "speed"
    LABEL = tr_noop("SPEED")
    UNIT = "km/h"
    TEMPLATE = "888"
    DEFAULT_SIZE = (170, 84)

    def _value_text(self) -> str:
        return format_speed_kmh(self._snap.get("view_speed_kmh"))
