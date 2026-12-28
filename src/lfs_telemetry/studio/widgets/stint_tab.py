"""Stint tab — how the car and the pace change lap after lap.

Rebuilds when the shared stint selection publishes its ordered laps:

* tiles with the figures of the stint: laps, best and mean lap,
  consistency, theoretical best and its gap, pace trend, fuel per lap
  and laps of fuel left, top speed and peak accelerations;
* one line of text for what the tiles cannot say: the laps that are not
  in the averages and why, the laps with a pit stop;
* one legend for the four wheels, which stays in place while the charts
  scroll;
* a column of charts, one point per lap, that share the lap axis:

  - lap times: points joined by a line on an axis fitted to the times
    (never from zero), the best lap dashed, each point with its time.
    Laps that are not part of the stint proper (a launch from the grid,
    a lap through the pits) are hollow and do not stretch the axis;
  - fuel left at the end of each lap, from zero;
  - fuel used per lap, on a scale of its own (about 1 % a lap is a flat
    line at zero next to the 50 % that is left);
  - tyre temperature at the end of the lap, per wheel;
  - peak vertical load per wheel — proxy for suspension / chassis stress
    (LFS OutSim does not expose dynamic tyre pressures);
  - friction use (95th percentile) per wheel, with 1.0 marked;
  - grip index per wheel;
  - damper work: RMS damper speed per wheel.

A chart with nothing to draw (a capture without the wheel channels) is
hidden, not left empty. Units and the range of every axis come from
:mod:`lfs_telemetry.telemetry.display`.

Units, as the stint table gives them: every ``fuel_pct_*`` value is a
percentage of the tank (0..100), in ``per_lap`` and in ``trends`` alike.
"""

from __future__ import annotations

import contextlib
import html
import logging
import math
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyqtgraph as pg
from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtGui import QFont, QPen
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from ...telemetry import LapTelemetry, StintTelemetry
from ...telemetry.display import axis_range, display_for
from ...telemetry.sectors import shared_split_distances_m
from ...telemetry.session_naming import lap_index_of, without_lap_index
from .. import theme
from ..chart_theme import guide_color, style_plot, swatch_html
from ..i18n import tr
from ..models import LapLoader
from ..models.lap_set import LapSet
from ..signals import SignalBus
from ..theme import (
    WHEEL_ORDER_UI as _UI_WHEEL_ORDER,
)
from ..theme import trace_color
from ._chart_export import add_table_exports
from ._format import (
    EMDASH,
    LEVEL_CRITICAL,
    LEVEL_LOW,
    format_lap_time_s,
    format_signed_delta_s,
    fuel_laps_level,
)
from ._info_button import InfoButton
from ._session_help import session_help
from ._tiles import TileRow
from ._type import tabular_font

LOG = logging.getLogger(__name__)

# Separator between the notes of the line under the tiles.
_SEP = "  ·  "
# A theoretical best cannot be slower than the best lap; a gap below zero
# by more than rounding means the sector table had holes, so it is not shown.
_GAP_TOLERANCE_S = 1e-3
# Up to this many laps every lap gets its tick on the lap axis; beyond it
# they are thinned out (always to whole laps).
_MAX_LAP_TICKS = 25
# Up to this many laps every point has its value written beside it.
_MAX_POINT_LABELS = 14
# The lap axis has room for at least this many laps: the one point of a
# one-lap stint is not a bar across the window.
_MIN_LAP_SLOTS = 3
# Laps that failed to load are named one per line, up to this many.
_MAX_FAILURES_LISTED = 3
# A chart is never lower than this, title included: below it the lines
# of four wheels cannot be told apart. With room to spare the charts grow.
_CHART_MIN_HEIGHT = 170
# Every chart keeps this much for the numbers of its left axis, so that
# lap 3 is at the same place in all of them.
_LEFT_AXIS_WIDTH = 54
# What the tiles say for the fuel warnings the overlay and the dashboard share.
_FUEL_LEVELS = {LEVEL_LOW: "warn", LEVEL_CRITICAL: "bad"}

# A tile: its value, the note under it and its level (``None``: neutral).
TileValue = tuple[str, str, str | None]


def _fmt_time(s: float | None) -> str:
    return format_lap_time_s(s)


def _fmt_gap(s: float | None) -> str:
    return format_signed_delta_s(s)


def _number(value: object) -> float | None:
    """``value`` as a float when it is a finite real number, else ``None``.

    The stint table has NaN where a figure could not be worked out (the
    slope of a one-lap stint, for instance) and keys that may be absent.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float, np.integer, np.floating)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def damper_rms_mps(lap: LapTelemetry) -> dict[str, float]:
    """RMS damper speed of each wheel over the lap, in m/s.

    The damper speed is a derived channel (``wheel_<c>_susp_speed_mps``),
    so it is read from the enriched table. A wheel without data is left
    out. The chart shows it in mm/s (``telemetry.display``).
    """
    df = lap.enriched
    out: dict[str, float] = {}
    for corner in _UI_WHEEL_ORDER:
        column = f"wheel_{corner}_susp_speed_mps"
        if column not in df.columns:
            continue
        speeds = pd.to_numeric(df[column], errors="coerce").to_numpy(dtype=float)
        speeds = speeds[np.isfinite(speeds)]
        if speeds.size:
            out[corner] = float(np.sqrt(np.mean(speeds * speeds)))
    return out


# ---------------------------------------------------------------------------
# Laps that are loading, or that could not be loaded
# ---------------------------------------------------------------------------


def failed_laps_html(failed: Mapping[Path, str]) -> str:
    """The laps that could not be loaded and why, as rich text.

    One line per lap (the first few; the rest are counted). Empty when
    nothing failed.
    """
    lines = [
        html.escape(tr("Failed to load {name}: {error}").format(name=path.name, error=error))
        for path, error in list(failed.items())[:_MAX_FAILURES_LISTED]
    ]
    if len(failed) > _MAX_FAILURES_LISTED:
        lines.append(
            tr("… and {n} more lap(s) that could not be loaded.").format(
                n=len(failed) - _MAX_FAILURES_LISTED
            )
        )
    return "<br/>".join(lines)


def selection_status_html(
    requested: Sequence[Path], loaded: Collection[Path], failed: Mapping[Path, str]
) -> str:
    """What a tab says while none of the selected laps is there to show.

    "Loading" for as long as a lap is still on its way; once every lap
    has either arrived or failed, only the failures are left, so the tab
    never sits on "Loading" for a lap that is not coming.
    """
    pending = sum(1 for path in requested if path not in loaded and path not in failed)
    lines = []
    if pending:
        lines.append(tr("Loading {n} lap(s)…").format(n=pending))
    if failed:
        lines.append(failed_laps_html(failed))
    return "<br/>".join(lines)


def with_failures(notes: str, failed: Mapping[Path, str]) -> str:
    """``notes`` followed by the laps that could not be loaded, if any."""
    return "<br/>".join(part for part in (notes, failed_laps_html(failed)) if part)


# ---------------------------------------------------------------------------
# The figures of the stint: tiles and notes
# ---------------------------------------------------------------------------


def _column(df: pd.DataFrame, name: str) -> np.ndarray | None:
    """A column of the per-lap table as floats, or ``None`` if it has no value."""
    if name not in df.columns:
        return None
    values = pd.to_numeric(df[name], errors="coerce").to_numpy(dtype=float)
    return values if np.isfinite(values).any() else None


def _flags(df: pd.DataFrame, name: str) -> np.ndarray:
    """A yes/no column of the per-lap table; all "no" when the table lacks it."""
    if name not in df.columns:
        return np.zeros(len(df), dtype=bool)
    return df[name].fillna(False).astype(bool).to_numpy()


def _in_stint(stint: StintTelemetry, df: pd.DataFrame) -> np.ndarray:
    """One flag per lap shown: whether it is a lap of the stint proper.

    Those are the laps that enter the averages; a launch from the grid,
    a lap into the pits and the lap out of them do not.
    """
    if "lap_index" not in df.columns:
        return np.ones(len(df), dtype=bool)
    return df["lap_index"].isin(stint.stint_lap_indices).to_numpy(dtype=bool)


def _lap_of(values: np.ndarray | None, numbers: Sequence[int], *, highest: bool) -> str:
    """``L<number>`` of the lap with the highest (or lowest) of ``values``; "" without one."""
    if values is None or not np.isfinite(values).any():
        return ""
    at = int(np.nanargmax(values) if highest else np.nanargmin(values))
    return f"L{numbers[at]}" if at < len(numbers) else ""


def _comparable_times(stint: StintTelemetry) -> dict[int, int]:
    """Recorded milliseconds by chart row, for eligible laps of one car and track."""
    df = stint.per_lap
    times = _column(df, "lap_time_s")
    if times is None:
        return {}
    eligible = _in_stint(stint, df) & np.isfinite(times) & (times > 0)
    if stint.invalid_lap_indices:
        eligible &= ~df["lap_index"].isin(stint.invalid_lap_indices).to_numpy()
    rows = np.flatnonzero(eligible)
    if len(rows) < 2:
        return {}
    first = stint.laps[rows[0]].facts
    if not first.car or not first.track:
        return {}
    for i in rows[1:]:
        facts = stint.laps[i].facts
        if (facts.car, facts.track) != (first.car, first.track):
            return {}
    return {int(i): round(times[i] * 1000) for i in rows}


def _consecutive(previous: LapTelemetry, current: LapTelemetry) -> bool:
    """Rows in the selection can skip laps, restart numbering or span sessions."""
    a, b = previous.source_path, current.source_path
    if a is None or b is None or a.parent != b.parent:
        return False
    first, second = lap_index_of(a), lap_index_of(b)
    if first is None or second != first + 1:
        return False
    return without_lap_index(a.stem) == without_lap_index(b.stem)


def _theoretical_tile(stint: StintTelemetry) -> TileValue:
    try:
        # Over the sectors the Sectors tab shows (the track's splits when
        # the laps have them), so the two tabs give the same figure.
        best = stint.theoretical_best_lap(boundaries_m=shared_split_distances_m(stint.laps))
    except Exception:
        LOG.warning("theoretical best lap could not be computed", exc_info=True)
        return ("", "", None)
    theoretical = _number(best.get("theoretical_best_s")) if best else None
    if theoretical is None or theoretical <= 0.0:
        return ("", "", None)
    note = ""
    gap = _number(best.get("gap_s"))
    if gap is not None and gap >= -_GAP_TOLERANCE_S:
        # This compares two sums of sectors. The recorded time in the
        # adjacent tile can differ from a crossing interpolated in the data.
        note = tr("Gap by sectors {gap} s").format(gap=f"{max(gap, 0.0):.3f}")
    return (_fmt_time(theoretical), note, None)


def _pace_tiles(
    stint: StintTelemetry, df: pd.DataFrame, trends: dict[str, Any], numbers: Sequence[int]
) -> dict[str, TileValue]:
    """Laps, best and mean lap, consistency, theoretical best and pace trend."""
    tiles: dict[str, TileValue] = {}
    car = str(trends.get("car") or "?")
    track = str(trends.get("track") or "?")
    tiles["laps"] = (str(len(df)), f"{car} · {track}", None)

    times = _column(df, "lap_time_s")
    counted = np.where(_in_stint(stint, df), times, np.nan) if times is not None else None
    best = _number(trends.get("lap_time_best_s"))
    tiles["best"] = (
        _fmt_time(best) if best is not None else "",
        _lap_of(counted, numbers, highest=False) if best is not None else "",
        None,
    )
    averaged = int(_number(trends.get("num_laps")) or 0)
    mean = _number(trends.get("lap_time_mean_s"))
    tiles["mean"] = (
        _fmt_time(mean) if mean is not None else "",
        tr("over {n} lap(s)").format(n=averaged) if mean is not None else "",
        None,
    )
    # One lap has no spread: a deviation of zero would read as perfection.
    spread = _number(trends.get("lap_time_stdev_s")) if averaged >= 2 else None
    tiles["consistency"] = (
        f"±{spread:.3f} s" if spread is not None else "",
        tr("standard deviation") if spread is not None else "",
        None,
    )
    tiles["theoretical"] = _theoretical_tile(stint)
    # A slope needs two laps: with one it is NaN and says nothing.
    slope = _number(trends.get("pace_dropoff_s_per_lap"))
    if slope is None:
        tiles["pace"] = ("", "", None)
    else:
        # The fitted slope need not describe every individual lap.
        text = _fmt_gap(slope) if abs(slope) >= 0.0005 else "0.000"
        two_times = counted is not None and np.isfinite(counted).sum() == 2
        note = tr("2 laps · one interval") if two_times else tr("Change per lap")
        tiles["pace"] = (f"{text} s", note, None)
    return tiles


def _fuel_tiles(df: pd.DataFrame, trends: dict[str, Any]) -> dict[str, TileValue]:
    """Fuel used per lap (% of the tank) and the laps the tank still holds."""
    tiles: dict[str, TileValue] = {}
    # Already a percentage, like the per-lap column it is the mean of.
    mean = _number(trends.get("fuel_pct_per_lap_mean"))
    used = _column(df, "fuel_pct_used")
    note = ""
    if used is not None:
        note = tr("{total:.2f} % used in all").format(total=float(np.nansum(used)))
    tiles["fuel_lap"] = (f"{mean:.2f} %" if mean is not None else "", note, None)

    left = _number(trends.get("fuel_laps_remaining"))
    at_end = _column(df, "fuel_pct_end")
    note = ""
    if left is not None:  # the level the laps are worked out from
        note = tr("{pct:.1f} % in the tank").format(pct=trends["fuel_left_frac"] * 100.0)
    elif at_end is not None:
        last = at_end[np.isfinite(at_end)][-1]
        note = tr("{pct:.1f} % in the tank").format(pct=float(last))
    tiles["fuel_left"] = (
        tr("{laps:.1f} laps").format(laps=left) if left is not None else "",
        note,
        _FUEL_LEVELS.get(fuel_laps_level(left) or ""),
    )
    return tiles


def _peak_tiles(df: pd.DataFrame, numbers: Sequence[int]) -> dict[str, TileValue]:
    """Top speed and peak accelerations, each with the lap it was reached in."""
    tiles: dict[str, TileValue] = {}
    top = _column(df, "top_speed_kmh")
    tiles["top_speed"] = (
        f"{float(np.nanmax(top)):.1f} km/h" if top is not None else "",
        _lap_of(top, numbers, highest=True),
        None,
    )
    for key, column in (("peak_lat", "peak_lat_g"), ("peak_long", "peak_long_g")):
        values = _column(df, column)
        size = np.abs(values) if values is not None else None
        tiles[key] = (
            f"{float(np.nanmax(size)):.2f} g" if size is not None else "",
            _lap_of(size, numbers, highest=True),
            None,
        )
    return tiles


def stint_tiles(stint: StintTelemetry, numbers: Sequence[int]) -> dict[str, TileValue]:
    """``{key: (value, note, level)}`` of the tiles of the tab; ``numbers`` label the laps.

    A figure the stint does not have (the trend of a single lap, the fuel
    of a capture without it) has an empty value: its tile shows a dash.
    """
    df = stint.per_lap
    trends = stint.trends
    return {
        **_pace_tiles(stint, df, trends, numbers),
        **_fuel_tiles(df, trends),
        **_peak_tiles(df, numbers),
    }


def _left_out_note(df: pd.DataFrame, left_out: np.ndarray, numbers: Sequence[int]) -> str:
    """Which of the laps shown are not in the averages, and why.

    When they are exactly the laps started from the grid, that is said;
    a stint that leaves out other laps as well (a pit stop, a lap that is
    not whole) gets the general wording.
    """
    laps = ", ".join(f"L{number}" for number, out in zip(numbers, left_out, strict=False) if out)
    if np.array_equal(left_out, _flags(df, "is_race_start")):
        return tr("Not in the averages (standing start): {laps}").format(laps=laps)
    return tr("Not in the averages (standing start, pit stop or incomplete lap): {laps}").format(
        laps=laps
    )


def stint_notes_html(stint: StintTelemetry, numbers: Sequence[int]) -> str:
    """The line under the tiles: laps left out of the averages, laps with a pit stop."""
    df = stint.per_lap
    parts: list[str] = []
    # The charts show every lap; the averages leave some out (the laps
    # started from the grid, at least). Say which, instead of letting the
    # mean of the tiles disagree with the points of the chart.
    left_out = ~_in_stint(stint, df)
    if left_out.any():
        parts.append(_left_out_note(df, left_out, numbers))
    stops = _flags(df, "pit_in_lap")
    if stops.any():
        parts.append(
            tr("Pit stop in: {laps}").format(
                laps=", ".join(
                    f"L{number}" for number, stop in zip(numbers, stops, strict=False) if stop
                )
            )
        )
    return _SEP.join(html.escape(part) for part in parts)


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------


def _fuel_color() -> str:
    return "#904d00" if theme.current_skin().light else theme.FUEL_COLOR


def _dashed_pen(color: str) -> QPen:
    pen = QPen(pg.mkColor(color))
    pen.setStyle(Qt.PenStyle.DashLine)
    pen.setCosmetic(True)
    return pen


def _clock(seconds: float, decimals: int) -> str:
    """``seconds`` as a driver reads a lap time: ``1:48.5``, ``58.5``."""
    minutes, rest = divmod(round(seconds, decimals), 60.0)
    width = decimals + 3 if decimals else 2
    return f"{int(minutes)}:{rest:0{width}.{decimals}f}" if minutes else f"{rest:.{decimals}f}"


def lap_time_ticks(low: float, high: float) -> list[tuple[float, str]]:
    """Ticks of a lap-time axis from ``low`` to ``high`` seconds: few, round, as ``m:ss``."""
    span = high - low
    step = next(
        (s for s in (0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 15.0, 30.0, 60.0) if span / s <= 5.0),
        120.0,
    )
    decimals = 0 if step >= 1.0 else (1 if step in (0.5, 0.1) else 2)
    first = math.ceil(low / step - 1e-9)
    last = math.floor(high / step + 1e-9)
    return [(k * step, _clock(k * step, decimals)) for k in range(first, last + 1)]


class _Chart(QWidget):
    """One chart of the page: a title and a plot, shown or hidden as one."""

    def __init__(self, title: str, unit: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.title = title
        self.unit = unit
        # References to the values used to draw this chart, before clipping
        # or dropping missing points. Only build a table on export.
        self.numbers: Sequence[int] = ()
        self.columns: dict[str, np.ndarray] = {}
        self._wheel_keys: dict[str, str] = {}
        self._guide: pg.InfiniteLine | None = None
        self._title = QLabel(self)
        self._title.setWordWrap(True)
        self._title.setTextFormat(Qt.TextFormat.RichText)
        theme.set_style(
            self._title, "color:@ink; font-size:10pt; font-weight:600; padding-left:2px;"
        )

        self._view = pg.PlotWidget(self)
        # The page scrolls with the wheel wherever the pointer is: a plot
        # that took it would zoom instead, and nothing here needs a zoom.
        self._view.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.plot: pg.PlotItem = self._view.getPlotItem()
        self.plot.setMenuEnabled(False)
        self.plot.hideButtons()
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.showGrid(x=False, y=True, alpha=0.12)
        left = self.plot.getAxis("left")
        left.setWidth(_LEFT_AXIS_WIDTH)
        bottom = self.plot.getAxis("bottom")
        for axis in (left, bottom):
            axis.setStyle(maxTickLevel=0)
            # Neither laps nor seconds are a quantity to rescale ("x0.001").
            axis.enableAutoSIPrefix(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(1)
        self.caption = QHBoxLayout()
        self.caption.setSpacing(6)
        self.caption.addWidget(self._title, 1)
        self._reading = QLabel(self)
        theme.set_style(
            self._reading,
            "color:@ink; font-size:10pt; font-weight:600; font-family:'@digits';",
        )
        self._reading.setTextFormat(Qt.TextFormat.RichText)
        self._reading.setWordWrap(True)
        self._reading.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._reading.hide()
        self.caption.addWidget(self._reading, 1)
        self.caption.addWidget(InfoButton(title, session_help(title)))
        layout.addLayout(self.caption)
        layout.addWidget(self._view, 1)
        self.setMinimumHeight(_CHART_MIN_HEIGHT)
        self.hide()

    def apply_skin(self) -> None:
        style_plot(self._view)
        text = html.escape(self.title)
        if self.unit:
            text += f" <span style='color:{theme.current_skin().soft}'>({html.escape(self.unit)})</span>"
        self._title.setText(text)

    def record(self, values: np.ndarray, wheel: str = "") -> None:
        """Keep the displayed series, including its label and unit, for the CSV."""
        name = f"{self.title} {wheel}" if wheel else self.title
        key = f"{name} [{self.unit}]" if self.unit else name
        self.columns[key] = values
        if wheel:
            self._wheel_keys[wheel] = key

    def read_lap(self, row: int) -> None:
        """Read a lap from the original, unclipped plot series, including missing points."""
        if row < 0 or row >= len(self.numbers) or not self.columns:
            if self._guide is not None:
                self.plot.removeItem(self._guide)
                self._guide = None
            self._reading.clear()
            self._reading.hide()
            return
        number = self.numbers[row]
        if self._guide is None:
            self._guide = pg.InfiniteLine(angle=90, pen=_dashed_pen(guide_color()), movable=False)
            self._guide.setZValue(1)
            self.plot.addItem(self._guide, ignoreBounds=True)
        self._guide.setValue(number)
        if self._wheel_keys:
            pieces = []
            for wheel, key in self._wheel_keys.items():
                value = _number(self.columns[key][row])
                text = f"{value:.2f}" if value is not None else EMDASH
                pieces.append(swatch_html(theme.wheel_color(wheel), f"{wheel}\u00a0{text}"))
            reading = " &nbsp; ".join(pieces)
        else:
            value = _number(next(iter(self.columns.values()))[row])
            if value is None:
                reading = EMDASH
            elif self.unit == "%":
                reading = f"{value:.2f} %"
            else:
                reading = _fmt_time(value)
        self._reading.setText(f"<b style='color:{guide_color()}'>L{number}</b> &nbsp; {reading}")
        self._reading.show()

    def export_table(self) -> pd.DataFrame:
        return pd.DataFrame({tr("Lap"): self.numbers, **self.columns}, copy=False)

    def label_lap_axis(self, shown: bool) -> None:
        """Name the lap axis under this chart, or leave only its numbers."""
        axis = self.plot.getAxis("bottom")
        if shown:
            axis.setLabel(tr("Lap"), color=theme.current_skin().soft)
        else:
            axis.showLabel(False)


class StintTab(QWidget):
    """Tiles with the figures of the stint and a column of per-lap charts."""

    def __init__(
        self,
        loader: LapLoader,
        signals: SignalBus,
        parent: QWidget | None = None,
        *,
        selection: LapSet | None = None,
    ) -> None:
        super().__init__(parent)
        self._signals = signals
        self._selection = selection or LapSet(loader, signals, self, compare=False)
        self._loaded = self._selection.loaded
        self._failed = self._selection.failed

        self._tiles = TileRow(self)
        for key, title in (
            ("laps", tr("Laps")),
            ("best", tr("Best lap")),
            ("mean", tr("Mean lap")),
            ("consistency", tr("Consistency")),
            ("theoretical", tr("Theoretical best")),
            ("pace", tr("Pace trend")),
            ("fuel_lap", tr("Fuel per lap")),
            ("fuel_left", tr("Fuel left")),
            ("top_speed", tr("Top speed")),
            ("peak_lat", tr("Peak lateral g")),
            ("peak_long", tr("Peak longitudinal g")),
        ):
            self._tiles.add_tile(key, title)

        # Status of the selection, and the notes of the stint.
        self._summary = QLabel(tr("No laps selected."), self)
        self._summary.setWordWrap(True)
        theme.set_style(self._summary, "color:@ink; padding:2px 2px;")
        self._summary.setTextFormat(Qt.TextFormat.RichText)

        # One legend for every per-wheel chart, outside the scrolling page.
        self._wheel_legend = QLabel(self)
        self._wheel_legend.setTextFormat(Qt.TextFormat.RichText)
        theme.set_style(self._wheel_legend, "color:@ink; padding:0 2px;")
        self._wheel_legend.hide()

        self._reader = QWidget(self)
        controls = QHBoxLayout(self._reader)
        controls.setContentsMargins(0, 0, 0, 0)
        self._lap_picker = QComboBox(self._reader)
        self._lap_picker.setAccessibleName(tr("Read lap"))
        self._lap_picker.setMaxVisibleItems(16)
        self._lap_picker.currentIndexChanged.connect(self._read_lap)
        controls.addWidget(QLabel(tr("Read lap")))
        controls.addWidget(self._lap_picker)
        reader_help = tr(
            "Choose a lap to compare its time with the fastest eligible lap. The previous "
            "lap is shown only when both laps are consecutive in the same session. "
            "A negative gap means faster."
        )
        controls.addWidget(
            InfoButton(tr("Read lap"), session_help(tr("Read lap")) + "\n\n" + reader_help)
        )
        self._times_ms: dict[int, int] = {}
        self._gaps = QLabel(self._reader)
        self._gaps.setTextFormat(Qt.TextFormat.RichText)
        self._gaps.setWordWrap(True)
        theme.set_style(self._gaps, "color:@soft; padding-left:6px;")
        controls.addWidget(self._gaps, 1)
        self._reader.hide()

        # The charts, top to bottom. Separate plots in one column: a chart
        # with nothing to draw is hidden and the others take its room.
        page = QWidget(self)
        self._c_times = _Chart(tr("Lap times"), "", page)
        self._c_fuel = _Chart(
            tr("Fuel left at the end of the lap"), display_for("fuel_pct_end").unit, page
        )
        self._c_fuel_used = _Chart(tr("Fuel used per lap"), display_for("fuel_pct_used").unit, page)
        self._c_tyre = _Chart(
            tr("Tyre temp end-of-lap"), display_for("tyre_temp_end_c_FL").unit, page
        )
        self._c_susp = _Chart(
            tr("Peak vertical load (suspension)"), display_for("vert_load_max_n_FL").unit, page
        )
        self._c_friction = _Chart(
            tr("Friction use p95 (circle saturation)"),
            display_for("friction_use_p95_FL").unit,
            page,
        )
        self._c_grip = _Chart(tr("Grip index (per wheel)"), display_for("grip_idx_FL").unit, page)
        self._c_damper = _Chart(
            tr("Damper work — RMS shaft speed"),
            display_for("damper_speed_rms_mps_FL").unit,
            page,
        )
        self._p_times = self._c_times.plot
        self._p_fuel = self._c_fuel.plot
        self._p_fuel_used = self._c_fuel_used.plot

        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 4, 0)
        page_layout.setSpacing(8)
        self._chart_laps: Sequence[LapTelemetry] = ()
        for chart in self._all_charts():
            add_table_exports(
                chart.caption,
                f"{chart.title} ({chart.unit})" if chart.unit else chart.title,
                chart._view,
                chart.export_table,
                lambda: self._chart_laps,
                legend=self._wheel_legend if chart in self._per_wheel_charts() else None,
            )
            page_layout.addWidget(chart, 1)
        page_layout.addStretch(0)

        # Items recreated each refresh; tracked so we can clear them.
        self._best_line: pg.InfiniteLine | None = None
        self._dyn_items: list[tuple[pg.PlotItem, pg.GraphicsObject]] = []

        # The charts keep a least height and share what there is beyond
        # it; when the window is lower than that, the page scrolls.
        self._scroll = QScrollArea(self)
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self._scroll.setWidget(page)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)
        layout.addWidget(self._tiles)
        layout.addWidget(self._summary)
        tools = QHBoxLayout()
        tools.addWidget(self._reader, 1)
        tools.addWidget(self._wheel_legend)
        layout.addLayout(tools)
        layout.addWidget(self._scroll, 1)

        # Wiring
        self._selection.changed.connect(self._refresh)
        self._chart_data: (
            tuple[StintTelemetry, pd.DataFrame, list[LapTelemetry], np.ndarray] | None
        ) = None
        self._apply_skin()
        theme.on_skin_change(self._apply_skin)

    def _apply_skin(self) -> None:
        self._wheel_legend.setText(
            html.escape(tr("Wheels:"))
            + " &nbsp; "
            + " &nbsp;&nbsp; ".join(
                swatch_html(theme.wheel_color(corner), corner) for corner in _UI_WHEEL_ORDER
            )
        )
        for chart in self._all_charts():
            chart.apply_skin()
        if self._chart_data is not None:
            # The summaries already contain all derived channels. Keep the
            # lap guide in place without reading any of the raw channels.
            index = self._lap_picker.currentIndex()
            self._draw_charts(*self._chart_data)
            self._lap_picker.setCurrentIndex(index)

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def _all_charts(self) -> list[_Chart]:
        return [
            self._c_times,
            self._c_fuel,
            self._c_fuel_used,
            self._c_tyre,
            self._c_susp,
            self._c_friction,
            self._c_grip,
            self._c_damper,
        ]

    def _per_wheel_charts(self) -> list[_Chart]:
        return [self._c_tyre, self._c_susp, self._c_friction, self._c_grip, self._c_damper]

    def _clear_plots(self) -> None:
        self._times_ms.clear()
        self._gaps.clear()
        with QSignalBlocker(self._lap_picker):
            self._lap_picker.clear()
        for plot, item in self._dyn_items:
            with contextlib.suppress(Exception):
                plot.removeItem(item)
        self._dyn_items.clear()
        self._best_line = None
        self._chart_laps = ()
        for chart in self._all_charts():
            chart.read_lap(-1)
            chart._wheel_keys.clear()
            chart.numbers = ()
            chart.columns.clear()
            chart.plot.getAxis("bottom").setTicks(None)
            chart.hide()
        self._wheel_legend.hide()
        self._reader.hide()

    def _read_lap(self, index: int) -> None:
        """The first entry clears the guide. Every other entry indexes an actual row."""
        for chart in self._all_charts():
            chart.read_lap(index - 1)
        self._gaps.setText(self._lap_gaps(index - 1))

    def _lap_gaps(self, row: int) -> str:
        """Signed differences from the recorded times, independent of plot clipping."""
        times = self._times_ms
        if row not in times:
            return ""
        numbers = self._c_times.numbers

        def gap(other: int, label: str) -> str:
            delta = times[row] - times[other]
            colour = (
                theme.current_skin().good
                if delta < 0
                else theme.current_skin().bad
                if delta > 0
                else theme.current_skin().ink
            )
            text = _fmt_gap(delta / 1000) if delta else "0.000"
            return (
                f"{html.escape(label)}&nbsp; "
                f"<span style=\"font-family:'{theme.current_skin().digits}'; "
                f'font-weight:600; color:{colour}">'
                f"{text}&nbsp;s</span>"
            )

        best = min(times, key=times.__getitem__)
        previous = row - 1 in times and _consecutive(
            self._chart_laps[row - 1], self._chart_laps[row]
        )
        if previous and best == row - 1:
            return gap(best, tr("vs L{n} (previous and best)").format(n=numbers[best]))
        parts = [
            html.escape(tr("Best lap"))
            if best == row
            else gap(best, tr("vs best L{n}").format(n=numbers[best]))
        ]
        if previous:
            parts.append(gap(row - 1, tr("vs previous L{n}").format(n=numbers[row - 1])))
        return " &nbsp; · &nbsp; ".join(parts)

    def _set_summary(self, text: str) -> None:
        """The line under the tiles; it takes no room when it has nothing to say."""
        self._summary.setText(text)
        self._summary.setVisible(bool(text))

    def _show_nothing(self, text: str) -> None:
        """No stint to show: ``text`` says why, and nothing of a previous selection stays."""
        self._tiles.clear_values()
        self._chart_data = None
        self._clear_plots()
        self._set_summary(text)

    def _refresh(self, ordered: list[LapTelemetry]) -> None:
        if not ordered:
            text = (
                selection_status_html(self._selection.paths, self._loaded, self._failed)
                if self._selection.paths
                else tr("No laps selected.")
            )
            self._show_nothing(text)
            return
        try:
            stint = StintTelemetry.from_laps(ordered)
            df = stint.per_lap
            numbers = stint.lap_indices
            tiles = stint_tiles(stint, numbers)
            notes = stint_notes_html(stint, numbers)
            in_stint = _in_stint(stint, df)
            # Metres per second in the table of this tab, as the channel is stored.
            per_lap = [damper_rms_mps(lap) for lap in stint.laps]
            df = df.assign(
                **{
                    f"damper_speed_rms_mps_{corner}": [rms.get(corner, np.nan) for rms in per_lap]
                    for corner in _UI_WHEEL_ORDER
                }
            )
        except Exception as exc:
            LOG.warning("the stint could not be built", exc_info=True)
            self._show_nothing(html.escape(tr("Stint build failed: {error}").format(error=exc)))
            return
        self._set_summary(with_failures(notes, self._failed))
        for key, (value, note, level) in tiles.items():
            self._tiles.tile(key).set_value(value, note, level=level)

        self._chart_data = stint, df, ordered, in_stint
        self._draw_charts(*self._chart_data)

    def _draw_charts(
        self,
        stint: StintTelemetry,
        df: pd.DataFrame,
        ordered: list[LapTelemetry],
        in_stint: np.ndarray,
    ) -> None:
        numbers = stint.lap_indices
        x = np.asarray(numbers, dtype=float)
        self._clear_plots()
        self._chart_laps = stint.laps
        self._times_ms = _comparable_times(stint)
        labelled = len(x) <= _MAX_POINT_LABELS
        shown = {
            self._c_times: self._render_lap_times(
                df,
                x,
                self._lap_colors(stint.laps, ordered),
                in_stint,
                _number(stint.trends.get("lap_time_best_s")),
                labelled,
            ),
            self._c_fuel: self._render_fuel_left(df, x, labelled),
            self._c_fuel_used: self._render_fuel_used(df, x, labelled),
            self._c_tyre: self._render_per_wheel(self._c_tyre, df, x, "tyre_temp_end_c_{c}"),
            # Peak vertical load per wheel: the closest thing to a
            # "suspension" indicator OutSim allows per lap.
            self._c_susp: self._render_per_wheel(self._c_susp, df, x, "vert_load_max_n_{c}"),
            # 1.0 = the whole friction circle in use on that wheel.
            self._c_friction: self._render_per_wheel(
                self._c_friction, df, x, "friction_use_p95_{c}", guide=1.0
            ),
            # 100 = never asked for grip, 0 = the whole patch slid all the way.
            self._c_grip: self._render_per_wheel(self._c_grip, df, x, "grip_idx_{c}"),
            # High values flag harsh kerb usage / a rough surface.
            self._c_damper: self._render_per_wheel(
                self._c_damper, df, x, "damper_speed_rms_mps_{c}"
            ),
        }
        self._lay_out_charts([chart for chart, drawn in shown.items() if drawn], numbers)

    def _lay_out_charts(self, charts: Sequence[_Chart], numbers: Sequence[int]) -> None:
        """Show ``charts`` on one lap axis, named once under the last of them."""
        if not charts:
            return
        ticks = self._lap_ticks(numbers)
        lead = charts[0].plot
        for chart in charts:
            chart.numbers = numbers
            chart.plot.getAxis("bottom").setTicks(ticks)
            chart.label_lap_axis(chart is charts[-1])
            # Linked to the first chart on show: the same lap is under the
            # same lap all the way down the page.
            chart.plot.setXLink(None if chart.plot is lead else lead)
            chart.show()
        first, last = min(numbers) - 0.5, max(numbers) + 0.5
        slots = 4 if len(numbers) == 1 else _MIN_LAP_SLOTS
        spare = max(slots - (last - first), 0.0) / 2.0
        lead.setXRange(first - spare, last + spare, padding=0)
        self._wheel_legend.setVisible(any(c in charts for c in self._per_wheel_charts()))
        with QSignalBlocker(self._lap_picker):
            self._lap_picker.addItem(tr("All laps"))
            self._lap_picker.addItems([f"L{number}" for number in numbers])
        self._reader.show()

    @staticmethod
    def _lap_ticks(numbers: Sequence[int]) -> list[list[tuple[float, str]]]:
        """Ticks of the lap axis: at the laps themselves, since there is no lap 1.5.

        Every lap up to a number of them; beyond it every second, third...
        lap, so that the numbers do not run into each other.
        """
        step = max(1, math.ceil(len(numbers) / _MAX_LAP_TICKS))
        return [[(float(number), str(number)) for number in list(numbers)[::step]]]

    # ------------------------------------------------------------------
    # Plot builders
    # ------------------------------------------------------------------

    @staticmethod
    def _lap_colors(laps: Sequence[LapTelemetry], selection: Sequence[LapTelemetry]) -> list[str]:
        """Colour of each lap: the one it has in the Telemetry tab.

        That colour goes with the position of the lap in the selection,
        whatever order or numbering the stint gives its laps.
        """
        position = {id(lap): index for index, lap in enumerate(selection)}
        return [trace_color(position.get(id(lap), index)) for index, lap in enumerate(laps)]

    def _add(self, plot: pg.PlotItem, item: pg.GraphicsObject, *, in_bounds: bool = True) -> None:
        plot.addItem(item, ignoreBounds=not in_bounds)
        self._dyn_items.append((plot, item))

    def _label(
        self,
        plot: pg.PlotItem,
        x: float,
        y: float,
        text: str,
        *,
        above: bool,
        colour: str | None = None,
        lean: float = 0.5,
        tag: str = "",
    ) -> None:
        """A small text over or under a point of ``plot``.

        ``lean`` is where the point is along the text (0.5: in its
        middle), so that the text of a point at the edge of the chart
        stays inside it. ``tag`` is a word added in the colour of a pit
        stop.
        """
        colour = colour or theme.current_skin().ink
        anchor = (lean, 1.15 if above else -0.15)
        if tag:
            label = pg.TextItem(
                html=(
                    f"<span style='color:{colour}'>{html.escape(text)}</span> "
                    f"<span style='color:{theme.current_skin().bad}'>{html.escape(tag)}</span>"
                ),
                anchor=anchor,
            )
        else:
            label = pg.TextItem(text, color=colour, anchor=anchor)
        label.setFont(tabular_font(label.textItem.font(), minimum=9, weight=QFont.Weight.DemiBold))
        label.setZValue(11)
        label.setPos(x, y)
        self._add(plot, label, in_bounds=False)

    def _render_lap_times(
        self,
        df: pd.DataFrame,
        x: np.ndarray,
        colors: Sequence[str],
        in_stint: np.ndarray,
        best_s: float | None,
        labelled: bool,
    ) -> bool:
        """A point per lap joined by a line and, dashed, ``best_s``: the best lap of the tiles.

        The axis is that of the laps of the stint proper (``in_stint``).
        The others are hollow, and one that is off that axis (a launch
        from the grid is seconds slower) is a hollow arrow at its edge,
        with its time: it is shown and it does not flatten the rest.
        """
        stored = _column(df, "lap_time_s")
        if stored is None:
            return False
        plot = self._p_times
        rule = display_for("lap_time_s")
        y = rule.shown(stored)
        finite = np.isfinite(y)
        counted = in_stint & finite
        limits = axis_range([("lap_time_s", stored[counted if counted.any() else finite])])
        low, high = limits or (0.0, 1.0)

        if counted.sum() >= 2:
            # Give tightly matched laps a readable scale, keeping the usual
            # outlier handling and at least five tenths of context.
            fastest, slowest = float(y[counted].min()), float(y[counted].max())
            if 0 < slowest - fastest <= 0.25:
                center = round((fastest + slowest) * 5) / 10
                low, high = center - 0.25, center + 0.25
            self._add(
                plot,
                pg.PlotDataItem(
                    x[counted], y[counted], pen=pg.mkPen(theme.current_skin().soft, width=2)
                ),
            )
        if best_s is not None:
            self._best_line = pg.InfiniteLine(
                pos=float(rule.shown(best_s)),
                angle=0,
                pen=_dashed_pen(theme.current_skin().good),
                movable=False,
            )
            self._add(plot, self._best_line, in_bounds=False)

        stops = _flags(df, "pit_in_lap")
        self._c_times.columns[f"{tr('Lap time')} [{rule.unit}]"] = y
        self._c_times.columns[tr("Included in averages")] = in_stint
        self._c_times.columns[tr("PIT")] = stops
        # A lap off the axis is an arrow just inside the edge it left by.
        inset = 0.08 * (high - low)
        at = np.clip(y, low + inset, high - inset)
        at = np.where((y >= low) & (y <= high), y, at)
        symbols = ["t1" if value > high else "t" if value < low else "o" for value in y]
        points = pg.ScatterPlotItem(
            x=x[finite],
            y=at[finite],
            size=11,
            symbol=[s for s, ok in zip(symbols, finite, strict=True) if ok],
            # Hollow: a lap that is not in the averages.
            brush=[
                pg.mkBrush(color)
                if inside
                else pg.mkBrush(
                    theme.current_skin().panel
                    if theme.current_skin().key == "classic"
                    else theme.current_skin().paper
                )
                for color, inside, ok in zip(colors, in_stint, finite, strict=True)
                if ok
            ],
            pen=[
                pg.mkPen(theme.current_skin().bg, width=1) if inside else pg.mkPen(color, width=2)
                for color, inside, ok in zip(colors, in_stint, finite, strict=True)
                if ok
            ],
        )
        points.setZValue(10)
        self._add(plot, points, in_bounds=False)

        last = len(x) - 1
        for index in np.flatnonzero(finite):
            off_axis = symbols[index] != "o"
            # With many laps only what stands out has its time: the best
            # lap, the laps left out of the averages, the laps off the axis.
            named = labelled or stored[index] == best_s or not in_stint[index] or off_axis
            if not (named or stops[index]):
                continue
            self._label(
                plot,
                float(x[index]),
                float(at[index]),
                _fmt_time(float(stored[index])),
                # Over the point in the lower half of the chart, under it in the upper one.
                above=bool(at[index] < (low + high) / 2.0),
                colour=theme.current_skin().ink if in_stint[index] else theme.current_skin().soft,
                # The first and the last lap of a long stint are at the edges.
                lean=0.5 if labelled else (0.2 if index == 0 else 0.8 if index == last else 0.5),
                tag=tr("PIT") if stops[index] else "",
            )
        plot.getAxis("left").setTicks([lap_time_ticks(low, high)])
        plot.setYRange(low, high, padding=0)
        return True

    def _render_fuel_left(self, df: pd.DataFrame, x: np.ndarray, labelled: bool) -> bool:
        """What is left in the tank at the end of each lap, on an axis from zero."""
        stored = _column(df, "fuel_pct_end")
        if stored is None:
            return False
        plot = self._p_fuel
        rule = display_for("fuel_pct_end")
        y = rule.shown(stored)
        self._c_fuel.record(y)
        curve = pg.PlotDataItem(
            x,
            y,
            pen=pg.mkPen(_fuel_color(), width=2),
            symbol="o",
            symbolSize=7,
            symbolBrush=_fuel_color(),
            symbolPen=None,
            connect="finite",
            name=tr("remaining @ end"),
        )
        self._add(plot, curve)
        low, high = axis_range([("fuel_pct_end", stored)]) or (0.0, 100.0)
        if labelled:
            for index in np.flatnonzero(np.isfinite(y)):
                self._label(
                    plot,
                    float(x[index]),
                    float(y[index]),
                    f"{y[index]:.1f}",
                    above=bool(y[index] < (low + high) / 2.0),
                )
        plot.setYRange(low, high, padding=0)
        return True

    def _render_fuel_used(self, df: pd.DataFrame, x: np.ndarray, labelled: bool) -> bool:
        """What each lap used, as bars from zero on a scale of their own."""
        stored = _column(df, "fuel_pct_used")
        if stored is None:
            return False
        plot = self._p_fuel_used
        rule = display_for("fuel_pct_used")
        y = rule.shown(stored)
        self._c_fuel_used.record(y)
        known = np.isfinite(y)  # a lap with a refuel has no consumption
        bars = pg.BarGraphItem(
            x=x[known],
            height=y[known],
            width=0.4,
            brush=pg.mkBrush(_fuel_color()),
            pen=pg.mkPen(theme.current_skin().bg, width=1),
        )
        self._add(plot, bars)
        low, high = axis_range([("fuel_pct_used", stored)]) or (0.0, 1.0)
        if labelled:
            for index in np.flatnonzero(known):
                inside = y[index] > low + 0.8 * (high - low)
                self._label(
                    plot,
                    float(x[index]),
                    float(y[index]),
                    f"{y[index]:.2f}",
                    above=not inside,
                    colour=theme.current_skin().bg if inside else theme.current_skin().ink,
                )
        plot.setYRange(low, high, padding=0)
        return True

    def _render_per_wheel(
        self,
        chart: _Chart,
        df: pd.DataFrame,
        x: np.ndarray,
        column: str,
        *,
        guide: float | None = None,
    ) -> bool:
        """One line per wheel from the per-lap columns named by ``column``.

        ``column`` holds ``{c}`` where the wheel code goes. ``guide``
        draws a dashed horizontal reference, which the axis keeps in
        view. Returns whether any wheel had something to draw.
        """
        plot = chart.plot
        series: list[tuple[str, np.ndarray]] = []
        for corner in _UI_WHEEL_ORDER:
            name = column.format(c=corner)
            stored = _column(df, name)
            if stored is None:
                continue
            color = theme.wheel_color(corner)
            y = display_for(name).shown(stored)
            chart.record(y, corner)
            curve = pg.PlotDataItem(
                x,
                y,
                pen=pg.mkPen(color, width=2),
                symbol="o",
                symbolSize=6,
                symbolBrush=color,
                symbolPen=None,
                connect="finite",
                name=corner,
            )
            self._add(plot, curve)
            series.append((name, stored))
        if not series:
            return False
        if guide is not None:
            line = pg.InfiniteLine(
                pos=guide, angle=0, pen=_dashed_pen(theme.current_skin().soft), movable=False
            )
            self._add(plot, line, in_bounds=False)
            series.append((series[0][0], np.array([guide])))
        low, high = axis_range(series) or (0.0, 1.0)
        plot.setYRange(low, high, padding=0)
        return True


__all__ = [
    "StintTab",
    "damper_rms_mps",
    "failed_laps_html",
    "lap_time_ticks",
    "selection_status_html",
    "stint_notes_html",
    "stint_tiles",
    "swatch_html",
    "with_failures",
]
