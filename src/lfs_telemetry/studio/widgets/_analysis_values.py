"""Differences and nearest-sample readings in the units of the analysis plots."""

from __future__ import annotations

import html
import math
from collections.abc import Sequence

from ...telemetry import LapTelemetry
from ...telemetry.display import FLAG, LINE, display_for
from ...telemetry.lap_kpis import Kpi
from .. import theme
from ..chart_theme import swatch_html
from ..charts.lap_arrays import LapArrayCache
from ..charts.names import short_label, wheels_of
from ..i18n import tr
from ._format import EMDASH, format_gear


def comparison(figure: Kpi, reference: Kpi) -> str:
    """Compare the displayed precision. Shares differ in percentage points."""
    if figure.unit != reference.unit or figure.value is None or reference.value is None:
        return ""
    if not math.isfinite(figure.value) or not math.isfinite(reference.value):
        return ""
    precision = figure.decimals
    # Match the displayed operands, including their rounding at a half step.
    delta = float(f"{figure.value:.{precision}f}") - float(f"{reference.value:.{precision}f}")
    if not delta:
        return ""
    unit = tr("pp") if figure.unit == "%" else figure.unit
    number = f"{delta:+.{precision}f}".replace("-", "−")
    return f"{number} {unit}".rstrip()


def _reading(column: str, raw: float, *, detail: bool = False) -> Kpi:
    if not math.isfinite(raw):
        return Kpi(None)
    display = display_for(column)
    if display.kind == FLAG:
        return Kpi(raw, shown=tr("Yes") if raw else tr("No"))
    if column == "gear_lfs":
        return Kpi(raw, shown=format_gear(raw + 1, EMDASH))
    value = float(display.shown(raw))
    if detail:
        # Keep small changes in specialist channels visible even below 0.1.
        return Kpi(value, shown=f"{value:.6g} {display.unit}".rstrip())
    decimals = {"rpm": 0, "mm/s": 0, "g": 2, "kN": 2}.get(display.unit, 1)
    return Kpi(value, display.unit, decimals)


def reading_sample(columns: Sequence[str], comparing: bool) -> str:
    """Measure the translated channel names, reference and units before hovering."""
    number = "−888.88"
    other = tr("ref {value}").format(value=number)
    if len(columns) == 1:
        display = display_for(columns[0])
        text = f"{number} {display.unit}"
        if comparing:
            text += f"   {other} {display.unit}"
            if display.kind == LINE:
                text += f"   Δ {number} {display.unit}"
        return text
    wheels = wheels_of(columns)
    names = (
        [f"■ {key}" for key in wheels]
        if wheels
        else [short_label(column, columns) for column in columns]
    )
    reading = f"{number} {other}" if comparing else number
    return "   ".join(
        f"{name} {reading} {display_for(column).unit}"
        for column, name in zip(columns, names, strict=True)
    )


def _reference(value: str) -> str:
    ref = tr("ref {value}").format(value=value)
    return (
        f'<span style="color:{theme.current_skin().soft}; font-size:9pt; font-weight:400">'
        f"{html.escape(ref)}</span>"
    )


class LapReading:
    """Resolve the cursor once per lap and reuse it across all visible sections."""

    def __init__(self, cache: LapArrayCache, lap: LapTelemetry, kind: str, x: float) -> None:
        self._cache = cache
        self._lap = lap
        self._index = cache.nearest(lap, kind, x)

    def _figure(self, column: str, *, detail: bool = False) -> Kpi:
        if self._index is None:
            return Kpi(None)
        try:
            raw = self._cache.y(self._lap, column)[self._index]
        except (KeyError, TypeError, IndexError):
            return Kpi(None)
        return _reading(column, float(raw), detail=detail)

    def value(self, column: str, *, detail: bool = False) -> str:
        return self._figure(column, detail=detail).text(EMDASH)

    def section(self, columns: Sequence[str], reference: LapReading | None) -> str:
        """Show the selected sample first. A signed change is not a time gain or loss."""
        if len(columns) == 1:
            column = columns[0]
            figure = self._figure(column)
            value = figure.text(EMDASH)
            if reference is not None:
                other = reference._figure(column)
                value += f" &nbsp; {_reference(other.text(EMDASH))}"
                if display_for(column).kind == LINE:
                    change = comparison(figure, other)
                    if change:
                        value += f" &nbsp; Δ {html.escape(change)}"
            return value
        wheels = wheels_of(columns)
        values = []
        for i, column in enumerate(columns):
            name = wheels[i] if wheels else short_label(column, columns)
            # Use the same wheel key as the stint legend. The letters stay
            # readable even where the colour alone is hard to distinguish.
            key = (
                swatch_html(theme.wheel_color(name), name)
                if wheels
                else f'<span style="color:{theme.current_skin().soft}">{html.escape(name)}</span>'
            )
            value = self.value(column)
            if reference is not None:
                # The two measurements use the same unit, even if one sample is missing.
                other_value = reference.value(column)
                unit = display_for(column).unit
                suffix = f" {unit}" if unit and (value != EMDASH or other_value != EMDASH) else ""
                value = (
                    f"{value.removesuffix(suffix)} "
                    f"{_reference(other_value.removesuffix(suffix))}{html.escape(suffix)}"
                )
            values.append(f"{key}&nbsp;{value}")
        return " &nbsp; ".join(values)
