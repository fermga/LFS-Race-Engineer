"""Stint tab — per-lap trends across the currently selected laps.

Listens for ``laps_selected`` on the shared :class:`SignalBus` and, as
the :class:`LapLoader` finishes loading each lap, rebuilds a stack of
charts, one point or bar per lap:

* lap times (bars in the lap's colour, the mean lap of the header dashed,
  pit stops marked)
* fuel: % of the tank used per lap (bars) and % left at lap end (line)
* tyre temperature at end-of-lap, per wheel (FL/FR/RL/RR)
* peak vertical load per wheel — proxy for suspension / chassis stress
  (LFS OutSim does not expose dynamic tyre pressures)
* friction use (95th percentile) per wheel
* grip index per wheel
* damper work: RMS damper speed per wheel

A text header above the plots aggregates the most useful stint-wide
numbers: best / mean / theoretical lap, pace drop-off, total fuel
used and laps remaining, peak Gs and the per-wheel tyre-temperature
trend across the stint (warm-up vs heat soak).

Units, as the stint table gives them: every ``fuel_pct_*`` value is a
percentage of the tank (0..100), in ``per_lap`` and in ``trends`` alike.
"""

from __future__ import annotations

import contextlib
import html
import itertools
import logging
import math
from collections import Counter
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
from ...telemetry.sectors import insim_split_distances_m
from ..i18n import tr
from ..models import LapLoader
from ..signals import SignalBus
from ..theme import (
    MUTED_COLOR,
    PANEL_COLOR,
    TEXT_COLOR,
    trace_color,
)
from ..theme import (
    WHEEL_COLORS as _WHEEL_COLORS,
)
from ..theme import (
    WHEEL_ORDER_UI as _UI_WHEEL_ORDER,
)
from ._format import format_lap_time_s, format_signed_delta_s

LOG = logging.getLogger(__name__)

# Separator between the items of one header line.
_SEP = "  •  "
# A theoretical best cannot be slower than the best lap; a gap below zero
# by more than rounding means the sector table had holes, so it is not shown.
_GAP_TOLERANCE_S = 1e-3
_PIT_COLOR = "#ff5d6c"
_BAR_EDGE_COLOR = "#202830"
# Up to this many laps every lap gets its tick on the x-axes; beyond it
# pyqtgraph spaces the ticks itself.
_MAX_LAP_TICKS = 25
# Laps that failed to load are named one per line, up to this many.
_MAX_FAILURES_LISTED = 3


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


def _own_lap_number(lap: LapTelemetry) -> int | None:
    """The lap's number in its session, when its summary carries one."""
    value = lap.summary.get("lap_index")
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        return None
    return int(value) if int(value) >= 0 else None


def stint_order(laps: Sequence[LapTelemetry]) -> list[LapTelemetry]:
    """``laps`` in the order the stint table has them.

    The Stint tab shows its laps in that order, whatever the order they
    were selected in; a tab that shows the same laps asks here, so both
    list them alike.
    """
    return list(StintTelemetry.from_laps(laps).laps)


def lap_numbers(laps: Sequence[LapTelemetry]) -> list[int]:
    """The number each lap is shown with ("L3"); ``laps`` in stint order.

    The rule of the stint table, so a lap has one number wherever it is
    shown: its own number in its session (``summary["lap_index"]``) when
    every lap has one and the numbers grow along the list, as those of
    the laps of one session do. In any other case (laps without a number,
    laps of several sessions) each lap gets its place in the list, from
    1, so two laps never share a label.
    """
    own = [_own_lap_number(lap) for lap in laps]
    numbered = [number for number in own if number is not None]
    if len(numbered) == len(own) and all(b > a for a, b in itertools.pairwise(numbered)):
        return numbered
    return list(range(1, len(laps) + 1))


def shared_boundaries(laps: Sequence[LapTelemetry]) -> list[float] | None:
    """Sector boundaries (m from the line) common to ``laps``, if they have any.

    The laps vote with their InSim split distances: the boundaries are
    the median over the laps that have the most common number of splits,
    provided those laps are more than half of the selection. A lap cut
    short (fewer splits) therefore does not decide for the others.
    ``None`` means "no usable splits": the caller falls back to equal
    sectors. The Stint and Sectors tabs both cut the laps here, so the
    theoretical best is the same figure in the two.
    """
    per_lap = [splits for splits in (insim_split_distances_m(lap) for lap in laps) if splits]
    if not per_lap:
        return None
    count, _votes = Counter(len(splits) for splits in per_lap).most_common(1)[0]
    agreeing = [splits for splits in per_lap if len(splits) == count]
    if 2 * len(agreeing) <= len(laps):
        return None
    return [float(x) for x in np.median(np.array(agreeing, dtype=float), axis=0)]


def sets_best_sectors(lap: LapTelemetry) -> bool:
    """Whether the sectors of ``lap`` compete for the best of each sector.

    Only those of a flying lap do, which is the rule of the stint's
    theoretical best: a launch from the grid is not comparable. A lap
    that says itself whether it is a flying one (``is_flying``) is
    believed; otherwise it is, unless it is a race start.
    """
    flying = getattr(lap, "is_flying", None)
    if isinstance(flying, (bool, np.bool_)):
        return bool(flying)
    return not bool(getattr(lap, "is_race_start", False))


def damper_rms_mm_s(lap: LapTelemetry) -> dict[str, float]:
    """RMS damper speed of each wheel over the lap, in mm/s.

    The damper speed is a derived channel (``wheel_<c>_susp_speed_mps``,
    in m/s), so it is read from the enriched table. A wheel without data
    is left out.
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
            out[corner] = float(np.sqrt(np.mean(speeds * speeds))) * 1000.0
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
            tr("\u2026 and {n} more lap(s) that could not be loaded.").format(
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
        lines.append(tr("Loading {n} lap(s)\u2026").format(n=pending))
    if failed:
        lines.append(failed_laps_html(failed))
    return "<br/>".join(lines)


def with_failures(header: str, failed: Mapping[Path, str]) -> str:
    """``header`` followed by the laps that could not be loaded, if any."""
    return f"{header}<br/>{failed_laps_html(failed)}" if failed else header


# ---------------------------------------------------------------------------
# Header text
# ---------------------------------------------------------------------------


def _column(df: pd.DataFrame, name: str) -> np.ndarray | None:
    """A column of the per-lap table as floats, or ``None`` if it has no value."""
    if name not in df.columns:
        return None
    values = pd.to_numeric(df[name], errors="coerce").to_numpy(dtype=float)
    return values if np.isfinite(values).any() else None


def _theoretical_best_text(stint: StintTelemetry) -> str:
    try:
        # Over the sectors the Sectors tab shows (the track's splits when
        # the laps have them), so the two tabs give the same figure.
        best = stint.theoretical_best_lap(boundaries_m=shared_boundaries(stint.laps))
    except Exception:
        LOG.warning("theoretical best lap could not be computed", exc_info=True)
        return ""
    theoretical = _number(best.get("theoretical_best_s")) if best else None
    if theoretical is None or theoretical <= 0.0:
        return ""
    text = tr("theoretical {time}").format(time=_fmt_time(theoretical))
    gap = _number(best.get("gap_s"))
    if gap is not None and gap >= -_GAP_TOLERANCE_S:
        text += tr(" (gap {gap})").format(gap=_fmt_gap(max(gap, 0.0)))
    return text


def _left_out_text(df: pd.DataFrame, count: int) -> str:
    """Why ``count`` of the laps shown are not in the averages.

    When they are exactly the laps started from the grid, that is said;
    a stint table that leaves out other laps as well (a pit stop, a lap
    that is not whole) gets the general wording.
    """
    standing = 0
    if "is_race_start" in df.columns:
        standing = int(df["is_race_start"].fillna(False).astype(bool).sum())
    if standing == count:
        return tr("{n} from a standing start (not in the averages)").format(n=count)
    return tr("{n} not in the averages (standing start, pit stop or incomplete lap)").format(
        n=count
    )


def _pace_line(stint: StintTelemetry, df: pd.DataFrame, trends: dict[str, Any]) -> str:
    """Laps shown, car and track, best / mean / theoretical lap and drop-off."""
    shown = len(df)
    parts = [
        tr("<b>{n}</b> lap(s) — {car} @ {track}").format(
            n=shown,
            car=html.escape(str(trends.get("car") or "?")),
            track=html.escape(str(trends.get("track") or "?")),
        )
    ]
    # The charts show every lap; the averages leave some out (the laps
    # started from the grid, at least). Say so instead of counting only
    # the laps averaged.
    averaged = _number(trends.get("num_laps"))
    if averaged is not None and 0 <= averaged < shown:
        parts.append(_left_out_text(df, shown - int(averaged)))
    best = _number(trends.get("lap_time_best_s"))
    if best is not None:
        parts.append(tr("best <b>{time}</b>").format(time=_fmt_time(best)))
    mean = _number(trends.get("lap_time_mean_s"))
    if mean is not None:
        parts.append(tr("mean {time}").format(time=_fmt_time(mean)))
    theoretical = _theoretical_best_text(stint)
    if theoretical:
        parts.append(theoretical)
    # A slope needs two laps: with one it is NaN and says nothing.
    drop_off = _number(trends.get("pace_dropoff_s_per_lap"))
    if drop_off is not None:
        parts.append(tr("drop-off {slope} s/lap").format(slope=_fmt_gap(drop_off)))
    return _SEP.join(parts)


def _fuel_parts(df: pd.DataFrame, trends: dict[str, Any]) -> list[str]:
    """Fuel used in total and per lap (% of the tank) and laps left."""
    parts: list[str] = []
    used = _column(df, "fuel_pct_used")
    if used is not None:
        parts.append(tr("fuel total <b>{total:.2f}</b> %").format(total=float(np.nansum(used))))
    # Already a percentage, like the per-lap column it is the mean of.
    mean = _number(trends.get("fuel_pct_per_lap_mean"))
    if mean is not None:
        parts.append(tr("avg {mean:.2f} %/lap").format(mean=mean))
    left = _number(trends.get("fuel_laps_remaining"))
    if left is not None:
        parts.append(tr("≈{laps:.1f} laps left").format(laps=left))
    return parts


def _fuel_and_peaks_line(df: pd.DataFrame, trends: dict[str, Any], numbers: Sequence[int]) -> str:
    """Fuel, peak accelerations, top speed and the laps with a pit stop."""
    parts = _fuel_parts(df, trends)
    for column, text in (
        ("peak_long_g", tr("peak long {g:.2f} g")),
        ("peak_lat_g", tr("peak lat {g:.2f} g")),
    ):
        values = _column(df, column)
        if values is not None:
            parts.append(text.format(g=float(np.nanmax(np.abs(values)))))
    top = _column(df, "top_speed_kmh")
    if top is not None:
        parts.append(tr("top {speed:.1f} km/h").format(speed=float(np.nanmax(top))))
    if "pit_in_lap" in df.columns:
        stops = df["pit_in_lap"].fillna(False).astype(bool).to_numpy()
        pit_laps = [f"L{number}" for number, stop in zip(numbers, stops, strict=False) if stop]
        if pit_laps:
            parts.append(
                tr("🔧 pit ×<b>{n}</b> ({laps})").format(n=len(pit_laps), laps=", ".join(pit_laps))
            )
    return _SEP.join(parts)


def _tyre_trend_line(df: pd.DataFrame) -> str:
    """End-of-lap tyre temperature of the last lap against the first.

    Positive = heat soak, negative = the tyres cooled down (a wet patch,
    a slower pace).
    """
    if len(df) < 2:
        return ""
    parts: list[str] = []
    for corner in _UI_WHEEL_ORDER:
        column = f"tyre_temp_end_c_{corner}"
        if column not in df.columns:
            continue
        temps = pd.to_numeric(df[column], errors="coerce").dropna()
        if len(temps) < 2:
            continue
        delta = float(temps.iloc[-1]) - float(temps.iloc[0])
        arrow = "↑" if delta > 0.5 else ("↓" if delta < -0.5 else "→")
        parts.append(f"{corner} {arrow}{delta:+.1f}")
    if not parts:
        return ""
    return tr("tyres Δ°C (last − first):") + "  " + "   ".join(parts)


def _grip_line(df: pd.DataFrame, trends: dict[str, Any]) -> str:
    """Mean grip index of each wheel and how it changes per lap."""
    parts: list[str] = []
    for corner in _UI_WHEEL_ORDER:
        values = _column(df, f"grip_idx_{corner}")
        if values is None:
            continue
        slope = _number(trends.get(f"grip_idx_slope_per_lap_{corner}"))
        slope_text = "--"
        if slope is not None:
            # Adding 0.0 turns a rounded "-0.0" into "+0.00".
            slope_text = tr("{slope:+.2f}/lap").format(slope=round(slope, 2) + 0.0)
        parts.append(f"{corner} {float(np.nanmean(values)):5.1f}% ({slope_text})")
    if not parts:
        return ""
    return tr("grip avg / trend:") + "  " + "   ".join(parts)


def stint_summary_html(stint: StintTelemetry, numbers: Sequence[int]) -> str:
    """The header of the tab for ``stint``; ``numbers`` label its laps."""
    df = stint.per_lap
    trends = stint.trends
    lines = (
        _pace_line(stint, df, trends),
        _fuel_and_peaks_line(df, trends, numbers),
        _tyre_trend_line(df),
        _grip_line(df, trends),
    )
    return "<br/>".join(line for line in lines if line)


# ---------------------------------------------------------------------------
# Plots
# ---------------------------------------------------------------------------


def _styled_plot(
    parent_layout: pg.GraphicsLayoutWidget,
    title: str,
    ylabel: str,
    row: int,
) -> pg.PlotItem:
    plot = parent_layout.addPlot(row=row, col=0)
    plot.setTitle(title, color=TEXT_COLOR, size="9pt")
    plot.showGrid(x=False, y=True, alpha=0.12)
    plot.getAxis("left").setLabel(ylabel, color=TEXT_COLOR)
    plot.getAxis("bottom").setLabel(tr("Lap #"), color=TEXT_COLOR)
    # Lap numbers are not a quantity to rescale ("Lap # (x0.001)").
    plot.getAxis("bottom").enableAutoSIPrefix(False)
    plot.getAxis("left").setTextPen(TEXT_COLOR)
    plot.getAxis("bottom").setTextPen(TEXT_COLOR)
    return plot


def _dashed_pen(color: str) -> QPen:
    pen = QPen(pg.mkColor(color))
    pen.setStyle(Qt.PenStyle.DashLine)
    pen.setCosmetic(True)
    return pen


class StintTab(QWidget):
    """Per-stint summary header + stacked per-lap trend charts."""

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

        # Header summary
        self._summary = QLabel(tr("No laps selected."), self)
        self._summary.setWordWrap(True)
        self._summary.setStyleSheet(f"color:{MUTED_COLOR}; padding:4px 6px;")
        self._summary.setTextFormat(Qt.TextFormat.RichText)

        # Stacked plots in a single GraphicsLayoutWidget so they share
        # width and align cleanly.
        self._gfx = pg.GraphicsLayoutWidget(parent=self)
        self._gfx.setBackground(PANEL_COLOR)
        self._gfx.ci.layout.setSpacing(2)
        self._gfx.ci.layout.setContentsMargins(2, 2, 2, 2)

        self._p_times = _styled_plot(self._gfx, tr("Lap times"), "s", row=0)
        self._p_fuel = _styled_plot(self._gfx, tr("Fuel"), "%", row=1)
        self._p_tyre = _styled_plot(
            self._gfx,
            tr("Tyre temp end-of-lap"),
            "°C",
            row=2,
        )
        self._p_susp = _styled_plot(
            self._gfx,
            tr("Peak vertical load (suspension)"),
            "kN",
            row=3,
        )
        self._p_friction = _styled_plot(
            self._gfx,
            tr("Friction use p95 (circle saturation)"),
            "",
            row=4,
        )
        self._p_grip = _styled_plot(
            self._gfx,
            tr("Grip index (per wheel)"),
            "%",
            row=5,
        )
        self._p_damper = _styled_plot(
            self._gfx,
            tr("Damper work — RMS shaft speed"),
            "mm/s",
            row=6,
        )
        # Link x-axes so zoom/pan stays in sync per lap index.
        for p in self._all_plots()[1:]:
            p.setXLink(self._p_times)
        for p in self._all_plots():
            p.setMinimumHeight(140)
        # The stacked plots together need ~7 * 140 px + spacing. Give
        # the GraphicsLayoutWidget an explicit minimum so the scroll
        # area below can scroll vertically instead of squashing them
        # when the tab is shorter than the combined plot stack.
        self._gfx.setMinimumHeight(7 * 140 + 60)

        # Items recreated each refresh; tracked so we can clear them.
        self._mean_line: pg.InfiniteLine | None = None
        self._dyn_items: list[pg.GraphicsObject] = []

        # Wrap the plot stack in a vertical scroll area so every chart
        # remains reachable on smaller windows (the tab used to clip
        # the lower plots — friction / grip / damper — with no way to
        # scroll to them).
        self._scroll = QScrollArea(self)
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self._scroll.setWidget(self._gfx)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)
        layout.addWidget(self._summary)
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
            self._reset()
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

    def _all_plots(self) -> list[pg.PlotItem]:
        return [
            self._p_times,
            self._p_fuel,
            self._p_tyre,
            self._p_susp,
            self._p_friction,
            self._p_grip,
            self._p_damper,
        ]

    def _clear_plots(self) -> None:
        for it in self._dyn_items:
            for plot in self._all_plots():
                with contextlib.suppress(Exception):
                    plot.removeItem(it)
        self._dyn_items.clear()
        if self._mean_line is not None:
            with contextlib.suppress(Exception):
                self._p_times.removeItem(self._mean_line)
            self._mean_line = None
        for plot in self._all_plots():
            legend = plot.legend
            if legend is not None:
                with contextlib.suppress(Exception):
                    legend.scene().removeItem(legend)
                plot.legend = None
        self._set_lap_ticks([])

    def _set_lap_ticks(self, numbers: Sequence[int]) -> None:
        """Tick the x-axes at the laps themselves: there is no lap 1.5."""
        ticks = None
        if 0 < len(numbers) <= _MAX_LAP_TICKS:
            ticks = [[(float(number), str(number)) for number in numbers]]
        for plot in self._all_plots():
            plot.getAxis("bottom").setTicks(ticks)

    def _reset(self) -> None:
        self._summary.setText(tr("No laps selected."))
        self._clear_plots()

    def _refresh(self) -> None:
        ordered = [self._loaded[p] for p in self._requested if p in self._loaded]
        if not ordered:
            # Nothing of this selection is here yet: the charts of the
            # previous one must not stay under a "Loading" header.
            self._clear_plots()
            self._summary.setText(
                selection_status_html(self._requested, self._loaded, self._failed)
            )
            return
        try:
            stint = StintTelemetry.from_laps(ordered)
            df = stint.per_lap
            numbers = lap_numbers(stint.laps)
            header = stint_summary_html(stint, numbers)
        except Exception as exc:
            LOG.warning("the stint could not be built", exc_info=True)
            self._clear_plots()
            self._summary.setText(
                html.escape(tr("Stint build failed: {error}").format(error=exc)),
            )
            return
        self._summary.setText(with_failures(header, self._failed))

        x = np.asarray(numbers, dtype=float)
        self._clear_plots()
        self._set_lap_ticks(numbers)
        self._render_lap_times(
            df,
            x,
            self._lap_colors(stint.laps, ordered),
            _number(stint.trends.get("lap_time_mean_s")),
        )
        self._render_fuel(df, x)
        self._render_per_wheel(self._p_tyre, df, x, "tyre_temp_end_c_{c}")
        # Peak vertical load per wheel, in kN: the closest thing to a
        # "suspension" indicator OutSim allows per lap.
        self._render_per_wheel(self._p_susp, df, x, "vert_load_max_n_{c}", scale=1e-3)
        # 1.0 = the whole friction circle in use on that wheel.
        self._render_per_wheel(self._p_friction, df, x, "friction_use_p95_{c}", guide=1.0)
        # 100 = plenty of grip in hand, 0 = none; 70 is a healthy level.
        self._render_per_wheel(self._p_grip, df, x, "grip_idx_{c}", guide=70.0)
        self._render_dampers(x, stint.laps)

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

    def _add(self, plot: pg.PlotItem, item: pg.GraphicsObject) -> None:
        plot.addItem(item)
        self._dyn_items.append(item)

    def _plot_wheel_line(
        self, plot: pg.PlotItem, x: np.ndarray, y: np.ndarray, corner: str
    ) -> None:
        color = _WHEEL_COLORS[corner]
        curve = plot.plot(
            x,
            y,
            pen=pg.mkPen(color, width=2),
            symbol="o",
            symbolSize=5,
            symbolBrush=color,
            symbolPen=None,
            name=corner,
        )
        self._dyn_items.append(curve)

    def _render_lap_times(
        self, df: pd.DataFrame, x: np.ndarray, colors: Sequence[str], mean_s: float | None
    ) -> None:
        """A bar per lap and, dashed, ``mean_s``: the mean the header gives.

        That is the mean of the laps the stint averages (a lap started
        from the grid is not pace), not of every bar; a stint that
        averages no lap has no line.
        """
        y = _column(df, "lap_time_s")
        if y is None:
            return
        bars = pg.BarGraphItem(
            x=x,
            height=y,
            width=0.6,
            brushes=[pg.mkBrush(color) for color in colors],
            pen=pg.mkPen(color=_BAR_EDGE_COLOR, width=1),
        )
        self._add(self._p_times, bars)
        if mean_s is not None:
            self._mean_line = pg.InfiniteLine(
                pos=mean_s,
                angle=0,
                pen=_dashed_pen(MUTED_COLOR),
                movable=False,
            )
            self._p_times.addItem(self._mean_line)
        self._render_pit_markers(df, x, float(np.nanmax(y)))
        self._p_times.getViewBox().autoRange()

    def _render_pit_markers(self, df: pd.DataFrame, x: np.ndarray, y_top: float) -> None:
        """A red marker above the bar of each lap with a pit stop."""
        if "pit_in_lap" not in df.columns:
            return
        pit_x = x[df["pit_in_lap"].fillna(False).astype(bool).to_numpy()]
        if pit_x.size == 0:
            return
        y_marker = y_top * 1.06 if y_top > 0 else 1.0
        scatter = pg.ScatterPlotItem(
            pit_x,
            np.full(pit_x.shape, y_marker),
            symbol="t1",
            size=14,
            brush=pg.mkBrush(_PIT_COLOR),
            pen=pg.mkPen(_BAR_EDGE_COLOR, width=1),
        )
        self._add(self._p_times, scatter)
        for xi in pit_x:
            label = pg.TextItem(tr("PIT"), color=_PIT_COLOR, anchor=(0.5, 1.4))
            label.setPos(float(xi), y_marker)
            self._add(self._p_times, label)

    def _render_fuel(self, df: pd.DataFrame, x: np.ndarray) -> None:
        plot = self._p_fuel
        plot.addLegend(offset=(8, 4), labelTextColor=TEXT_COLOR)
        used = _column(df, "fuel_pct_used")
        if used is not None:
            bars = pg.BarGraphItem(
                x=x,
                height=used,
                width=0.55,
                brush=pg.mkBrush("#4ea3ff"),
                pen=pg.mkPen(color=_BAR_EDGE_COLOR, width=1),
            )
            self._add(plot, bars)
            # BarGraphItem isn't picked up automatically by legend.
            sample = pg.PlotDataItem(pen=pg.mkPen("#4ea3ff", width=6))
            plot.legend.addItem(sample, tr("used / lap"))
        end = _column(df, "fuel_pct_end")
        if end is not None:
            curve = plot.plot(
                x,
                end,
                pen=pg.mkPen("#ffa040", width=2),
                symbol="o",
                symbolSize=6,
                symbolBrush="#ffa040",
                symbolPen=None,
                name=tr("remaining @ end"),
            )
            self._dyn_items.append(curve)
        plot.getViewBox().autoRange()

    def _render_per_wheel(
        self,
        plot: pg.PlotItem,
        df: pd.DataFrame,
        x: np.ndarray,
        column: str,
        *,
        scale: float = 1.0,
        guide: float | None = None,
    ) -> None:
        """One line per wheel from the per-lap columns named by ``column``.

        ``column`` holds ``{c}`` where the wheel code goes. ``guide``
        draws a dashed horizontal reference when anything was plotted.
        """
        plot.addLegend(offset=(8, 4), labelTextColor=TEXT_COLOR)
        drawn = False
        for corner in _UI_WHEEL_ORDER:
            y = _column(df, column.format(c=corner))
            if y is None:
                continue
            self._plot_wheel_line(plot, x, y * scale, corner)
            drawn = True
        if drawn and guide is not None:
            line = pg.InfiniteLine(pos=guide, angle=0, pen=_dashed_pen(MUTED_COLOR), movable=False)
            self._add(plot, line)
        plot.getViewBox().autoRange()

    def _render_dampers(self, x: np.ndarray, laps: Sequence[LapTelemetry]) -> None:
        """Per-lap RMS damper speed per wheel (mm/s).

        Proxy for the work done by the dampers over the lap — high
        values flag harsh kerb usage / a rough surface. ``laps`` are the
        laps of the stint, one per value of ``x``.
        """
        plot = self._p_damper
        plot.addLegend(offset=(8, 4), labelTextColor=TEXT_COLOR)
        per_lap = [damper_rms_mm_s(lap) for lap in laps]
        for corner in _UI_WHEEL_ORDER:
            y = np.array([rms.get(corner, np.nan) for rms in per_lap], dtype=float)
            if np.isfinite(y).any():
                self._plot_wheel_line(plot, x, y, corner)
        plot.getViewBox().autoRange()


__all__ = [
    "StintTab",
    "damper_rms_mm_s",
    "failed_laps_html",
    "lap_numbers",
    "selection_status_html",
    "sets_best_sectors",
    "shared_boundaries",
    "stint_order",
    "stint_summary_html",
    "with_failures",
]
