"""Stint tab — how the car and the pace change lap after lap.

Listens for ``laps_selected`` on the shared :class:`SignalBus` and, as
the :class:`LapLoader` finishes loading each lap, rebuilds the page:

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
from PySide6.QtCore import Qt
from PySide6.QtGui import QPen
from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget

from ...telemetry import LapTelemetry, StintTelemetry
from ...telemetry.display import axis_range, display_for
from ...telemetry.sectors import shared_split_distances_m
from ..i18n import tr
from ..models import LapLoader
from ..signals import SignalBus
from ..theme import (
    BEST_TIME_COLOR,
    BG_COLOR,
    FUEL_COLOR,
    LAP_LINE_COLOR,
    MUTED_COLOR,
    PANEL_COLOR,
    PIT_COLOR,
    SECONDARY_TEXT_COLOR,
    TEXT_COLOR,
    trace_color,
)
from ..theme import (
    WHEEL_COLORS as _WHEEL_COLORS,
)
from ..theme import (
    WHEEL_ORDER_UI as _UI_WHEEL_ORDER,
)
from ._format import (
    LEVEL_CRITICAL,
    LEVEL_LOW,
    format_lap_time_s,
    format_signed_delta_s,
    fuel_laps_level,
)
from ._tiles import TileRow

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
_MIN_LAP_SLOTS = 4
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


def swatch_html(colour: str, text: str) -> str:
    """One entry of a legend line (rich text): a square of ``colour``, then ``text``."""
    return f"<span style='color:{colour}'>■</span>&nbsp;{html.escape(text)}"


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
        note = tr("gap {gap}").format(gap=_fmt_gap(max(gap, 0.0)))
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
        text = _fmt_gap(slope)
        if float(text) > 0.0:
            note = tr("slower each lap")
        elif float(text) < 0.0:
            note = tr("quicker each lap")
        else:
            note = tr("steady pace")
        tiles["pace"] = (tr("{slope} s/lap").format(slope=text), note, None)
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
    if at_end is not None:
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
        text = html.escape(title)
        if unit:
            text += f" <span style='color:{SECONDARY_TEXT_COLOR}'>({html.escape(unit)})</span>"
        self._title = QLabel(text, self)
        self._title.setTextFormat(Qt.TextFormat.RichText)
        self._title.setStyleSheet(f"color:{TEXT_COLOR}; font-weight:600; padding-left:2px;")

        self._view = pg.PlotWidget(self)
        self._view.setBackground(PANEL_COLOR)
        # The page scrolls with the wheel wherever the pointer is: a plot
        # that took it would zoom instead, and nothing here needs a zoom.
        self._view.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.plot: pg.PlotItem = self._view.getPlotItem()
        self.plot.setMenuEnabled(False)
        self.plot.hideButtons()
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.showGrid(x=False, y=True, alpha=0.15)
        left = self.plot.getAxis("left")
        left.setWidth(_LEFT_AXIS_WIDTH)
        bottom = self.plot.getAxis("bottom")
        for axis in (left, bottom):
            axis.setTextPen(SECONDARY_TEXT_COLOR)
            # Neither laps nor seconds are a quantity to rescale ("x0.001").
            axis.enableAutoSIPrefix(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(1)
        layout.addWidget(self._title)
        layout.addWidget(self._view, 1)
        self.setMinimumHeight(_CHART_MIN_HEIGHT)
        self.hide()

    def label_lap_axis(self, shown: bool) -> None:
        """Name the lap axis under this chart, or leave only its numbers."""
        axis = self.plot.getAxis("bottom")
        if shown:
            axis.setLabel(tr("Lap"), color=SECONDARY_TEXT_COLOR)
        else:
            axis.showLabel(False)


class StintTab(QWidget):
    """Tiles with the figures of the stint and a column of per-lap charts."""

    def __init__(
        self,
        loader: LapLoader,
        signals: SignalBus,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._loader = loader
        self._signals = signals
        self._requested: list[Path] = []
        self._loaded: dict[Path, LapTelemetry] = {}
        # Selected laps the loader could not read, with its message.
        self._failed: dict[Path, str] = {}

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
        self._summary.setStyleSheet(f"color:{TEXT_COLOR}; padding:2px 2px;")
        self._summary.setTextFormat(Qt.TextFormat.RichText)

        # One legend for every per-wheel chart, outside the scrolling page.
        self._wheel_legend = QLabel(
            html.escape(tr("Wheels:"))
            + " &nbsp; "
            + " &nbsp;&nbsp; ".join(
                swatch_html(_WHEEL_COLORS[corner], corner) for corner in _UI_WHEEL_ORDER
            ),
            self,
        )
        self._wheel_legend.setTextFormat(Qt.TextFormat.RichText)
        self._wheel_legend.setStyleSheet(f"color:{TEXT_COLOR}; padding:0 2px;")
        self._wheel_legend.hide()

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
        self._p_tyre = self._c_tyre.plot
        self._p_susp = self._c_susp.plot
        self._p_friction = self._c_friction.plot
        self._p_grip = self._c_grip.plot
        self._p_damper = self._c_damper.plot

        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 4, 0)
        page_layout.setSpacing(8)
        for chart in self._all_charts():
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
        layout.addWidget(self._wheel_legend)
        layout.addWidget(self._scroll, 1)

        # Wiring
        signals.laps_selected.connect(self._on_laps_selected)
        loader.lap_loaded.connect(self._on_lap_loaded)
        loader.lap_failed.connect(self._on_lap_failed)

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _on_laps_selected(self, paths: list[Path]) -> None:
        self._requested = list(paths)
        keep = set(paths)
        self._loaded = {p: lap for p, lap in self._loaded.items() if p in keep}
        # Every lap that is not here is asked for again, failed or not.
        self._failed = {}
        if not paths:
            self._show_nothing(tr("No laps selected."))
            return
        for p in paths:
            if p not in self._loaded:
                self._loader.request(p)
        self._refresh()

    def _on_lap_loaded(self, path: Path, lap: LapTelemetry) -> None:
        if path not in self._requested:
            return
        self._failed.pop(path, None)
        self._loaded[path] = lap
        self._refresh()

    def _on_lap_failed(self, path: Path, message: str) -> None:
        if path not in self._requested:
            return
        self._failed[path] = message
        self._refresh()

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
        for plot, item in self._dyn_items:
            with contextlib.suppress(Exception):
                plot.removeItem(item)
        self._dyn_items.clear()
        self._best_line = None
        for chart in self._all_charts():
            chart.plot.getAxis("bottom").setTicks(None)
            chart.hide()
        self._wheel_legend.hide()

    def _set_summary(self, text: str) -> None:
        """The line under the tiles; it takes no room when it has nothing to say."""
        self._summary.setText(text)
        self._summary.setVisible(bool(text))

    def _show_nothing(self, text: str) -> None:
        """No stint to show: ``text`` says why, and nothing of a previous selection stays."""
        self._tiles.clear_values()
        self._clear_plots()
        self._set_summary(text)

    def _refresh(self) -> None:
        ordered = [self._loaded[p] for p in self._requested if p in self._loaded]
        if not ordered:
            # Nothing of this selection is here yet: the charts of the
            # previous one must not stay under a "Loading" line.
            self._show_nothing(selection_status_html(self._requested, self._loaded, self._failed))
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

        x = np.asarray(numbers, dtype=float)
        self._clear_plots()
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
            self._c_tyre: self._render_per_wheel(self._p_tyre, df, x, "tyre_temp_end_c_{c}"),
            # Peak vertical load per wheel: the closest thing to a
            # "suspension" indicator OutSim allows per lap.
            self._c_susp: self._render_per_wheel(self._p_susp, df, x, "vert_load_max_n_{c}"),
            # 1.0 = the whole friction circle in use on that wheel.
            self._c_friction: self._render_per_wheel(
                self._p_friction, df, x, "friction_use_p95_{c}", guide=1.0
            ),
            # 100 = plenty of grip in hand, 0 = none; 70 is a healthy level.
            self._c_grip: self._render_per_wheel(self._p_grip, df, x, "grip_idx_{c}", guide=70.0),
            # High values flag harsh kerb usage / a rough surface.
            self._c_damper: self._render_per_wheel(
                self._p_damper, df, x, "damper_speed_rms_mps_{c}"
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
            chart.plot.getAxis("bottom").setTicks(ticks)
            chart.label_lap_axis(chart is charts[-1])
            # Linked to the first chart on show: the same lap is under the
            # same lap all the way down the page.
            chart.plot.setXLink(None if chart.plot is lead else lead)
            chart.show()
        first, last = min(numbers) - 0.5, max(numbers) + 0.5
        spare = max(_MIN_LAP_SLOTS - (last - first), 0.0) / 2.0
        lead.setXRange(first - spare, last + spare, padding=0)
        self._wheel_legend.setVisible(any(c in charts for c in self._per_wheel_charts()))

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
        colour: str = TEXT_COLOR,
        lean: float = 0.5,
        tag: str = "",
    ) -> None:
        """A small text over or under a point of ``plot``.

        ``lean`` is where the point is along the text (0.5: in its
        middle), so that the text of a point at the edge of the chart
        stays inside it. ``tag`` is a word added in the colour of a pit
        stop.
        """
        anchor = (lean, 1.15 if above else -0.15)
        if tag:
            label = pg.TextItem(
                html=(
                    f"<span style='color:{colour}'>{html.escape(text)}</span> "
                    f"<span style='color:{PIT_COLOR}'>{html.escape(tag)}</span>"
                ),
                anchor=anchor,
            )
        else:
            label = pg.TextItem(text, color=colour, anchor=anchor)
        font = label.textItem.font()
        font.setPointSizeF(max(font.pointSizeF() * 0.9, 7.0))
        label.setFont(font)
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
            self._add(
                plot,
                pg.PlotDataItem(x[counted], y[counted], pen=pg.mkPen(LAP_LINE_COLOR, width=2)),
            )
        if best_s is not None:
            self._best_line = pg.InfiniteLine(
                pos=float(rule.shown(best_s)),
                angle=0,
                pen=_dashed_pen(BEST_TIME_COLOR),
                movable=False,
            )
            self._add(plot, self._best_line, in_bounds=False)

        stops = _flags(df, "pit_in_lap")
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
                pg.mkBrush(color) if inside else pg.mkBrush(PANEL_COLOR)
                for color, inside, ok in zip(colors, in_stint, finite, strict=True)
                if ok
            ],
            pen=[
                pg.mkPen(BG_COLOR, width=1) if inside else pg.mkPen(color, width=2)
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
                colour=TEXT_COLOR if in_stint[index] else SECONDARY_TEXT_COLOR,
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
        curve = pg.PlotDataItem(
            x,
            y,
            pen=pg.mkPen(FUEL_COLOR, width=2),
            symbol="o",
            symbolSize=7,
            symbolBrush=FUEL_COLOR,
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
        known = np.isfinite(y)  # a lap with a refuel has no consumption
        bars = pg.BarGraphItem(
            x=x[known],
            height=y[known],
            width=0.4,
            brush=pg.mkBrush(FUEL_COLOR),
            pen=pg.mkPen(BG_COLOR, width=1),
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
                    colour=BG_COLOR if inside else TEXT_COLOR,
                )
        plot.setYRange(low, high, padding=0)
        return True

    def _render_per_wheel(
        self,
        plot: pg.PlotItem,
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
        series: list[tuple[str, np.ndarray]] = []
        for corner in _UI_WHEEL_ORDER:
            name = column.format(c=corner)
            stored = _column(df, name)
            if stored is None:
                continue
            color = _WHEEL_COLORS[corner]
            curve = pg.PlotDataItem(
                x,
                display_for(name).shown(stored),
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
            line = pg.InfiniteLine(pos=guide, angle=0, pen=_dashed_pen(MUTED_COLOR), movable=False)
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
