"""Dampers tab — bump/rebound × low/high-speed histogram per wheel.

For the first selected lap this tab plots a damper-velocity histogram
per wheel, laid out like the car, and under each one a small table with
the following measurements:

* the average speed in rebound and in bump (mm/s),
* the share of the samples in the low- and high-speed range of each.

Everything shown comes from :func:`telemetry.damper_histogram.damper_histogram`
and follows its conventions:

* rebound (extension) is negative and on the left, bump (compression)
  is positive and on the right;
* the bars are the **share** of the samples in each speed bin, in
  percent, so two laps of different length can be laid over each other
  (a second selected lap is drawn as an outline, "B" against "A");
* zero and the low-speed boundary are bin edges: a bar is wholly low- or
  wholly high-speed, and the four quadrant percentages add up to 100;
* samples at exactly zero (the car standing still) are not in the
  histogram; their share is reported apart.

What the reader compares decides how it is drawn:

* the four histograms share one scale, on both axes: "the front left
  moves more than the rear right" is read off the height of the bars;
* the samples faster than the range of the histogram (kerbs, landings)
  are not left in its outermost bars, where they look like a peak at
  ±200 mm/s. They have a bar of their own after a gap, hatched, with
  their share written on it, and they do not set the scale;
* the regions are named over each plot (high rebound, low, high bump)
  and a legend says which lap is the filled one and which the outline.

The low-speed boundary defaults to ``DEFAULT_LOW_SPEED_MPS`` (25 mm/s),
the conventional split between chassis pitch/roll work and bump/kerb
work used by MoTeC, AIM RaceStudio and Cosworth Pi. It can be changed in
the toolbar to match the convention of a team.
"""

from __future__ import annotations

import contextlib
import html
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QResizeEvent
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from ...telemetry import LapTelemetry
from ...telemetry.damper_histogram import (
    DEFAULT_BIN_WIDTH_MPS,
    DEFAULT_LOW_SPEED_MPS,
    DEFAULT_MAX_ABS_MPS,
    DamperHistogram,
    damper_histogram,
)
from ...telemetry.display import axis_range, display_for
from .. import theme
from ..chart_theme import style_plot
from ..charts.lap_legend import lap_display_names
from ..i18n import tr
from ..models import LapLoader
from ..signals import SignalBus
from ..theme import (
    WHEEL_GRID_LAYOUT as _GRID_LAYOUT,
)
from ._chart_export import add_table_exports
from ._info_button import InfoButton
from ._session_help import session_help
from ._type import FONT_FAMILY
from .stint_tab import swatch_html

LOG = logging.getLogger(__name__)

# The histogram works in m/s; what is on screen is in the unit a damper
# speed is shown in (mm/s). The four wheels share one rule.
_SPEED = display_for("wheel_FL_susp_speed_mps")
# The quantity of the bars: its unit and the rule of its axis.
_SHARE = "damper_speed_share_pct"
# A capture always starts with one zero sample; a share of standing
# samples below this is not worth a line of text.
_ZERO_SHARE_WORTH_SHOWING_PCT = 0.05
# The bar of the samples beyond the range, in bins: how far from the last
# bin it stands and how wide it is.
_BEYOND_GAP_BINS = 2.0
_BEYOND_WIDTH_BINS = 2.0
# The speed axis is numbered every so many mm/s.
_SPEED_TICK = 50.0


def _mm(values_mps: object) -> np.ndarray:
    """Speeds of the histogram (m/s) in the unit shown."""
    return _SPEED.shown(values_mps)


def own_percent(hist: DamperHistogram) -> np.ndarray:
    """The bars of ``hist``, in percent, without what piles up in the outermost two.

    The histogram counts every sample faster than its range in the last
    bin of its side. Here those bins hold only the samples of their own
    5 mm/s; the rest is :attr:`DamperHistogram.beyond_rebound_pct` and
    :attr:`DamperHistogram.beyond_bump_pct`, drawn apart.
    """
    own = np.array(hist.percent, dtype=float)
    if own.size:
        own[0] -= hist.beyond_rebound_pct
        own[-1] -= hist.beyond_bump_pct
    return np.asarray(np.clip(own, 0.0, None), dtype=float)


def shared_share_range(histograms: list[DamperHistogram]) -> tuple[float, float]:
    """The one y range of every histogram drawn: up to the highest bar of them all.

    The bars of the samples beyond the range do not count: one kerb
    strike does not flatten the four distributions.
    """
    tops = [float(own_percent(hist).max()) for hist in histograms if hist.bins.size]
    limits = axis_range([(_SHARE, np.array([0.0, max(tops)]))]) if tops else None
    return limits or (0.0, 1.0)


_MIN_WHEEL_WIDTH = 390
_MIN_WHEEL_HEIGHT = 234


def _outline_color() -> str:
    skin = theme.current_skin()
    return skin.ink if skin.light else theme.COMPARE_OUTLINE_COLOR


def _th(text: str, span: int = 1, *, difference: bool = False) -> str:
    background = theme.current_skin().grid if difference else theme.current_skin().tile
    return (
        f"<th colspan='{span}' align='center' style='color:{theme.current_skin().ink}; font-weight:600;"
        f" background-color:{background}; font-size:9pt'>{html.escape(text)}</th>"
    )


def _td(text: str, *, difference: bool = False) -> str:
    # A higher speed or share is neither a gain nor a loss. Give B − A
    # its own neutral column rather than implying a judgement by colour.
    skin = theme.current_skin()
    style = (
        f'background-color:{skin.grid}; font-family:"{skin.digits}"; font-weight:600;'
        if difference
        else ""
    )
    return f"<td align='center' style='{style}'>{text}</td>"


def _row(label: str, cells: list[str]) -> str:
    return (
        f"<tr><td style='color:{theme.current_skin().ink}'>{html.escape(label)}</td>"
        + "".join(cells)
        + "</tr>"
    )


def _sides(hist: DamperHistogram) -> tuple[tuple[float, float, float], ...]:
    """Mean speed (shown unit), low- and high-speed share of rebound, then of bump."""
    return (
        (float(_mm(hist.rebound_avg_mps)), hist.rebound_low_pct, hist.rebound_high_pct),
        (float(_mm(hist.bump_avg_mps)), hist.bump_low_pct, hist.bump_high_pct),
    )


def _high_speed_comparison(
    histograms: dict[str, tuple[DamperHistogram, DamperHistogram | None]],
) -> str:
    """Compare B with A at table precision, retaining all equally large changes."""
    groups: dict[tuple[str, float], list[str]] = {}
    for corner, (a, b) in histograms.items():
        if not a.samples or b is None or not b.samples:
            continue
        for side, change in (
            (tr("Rebound"), b.rebound_high_pct - a.rebound_high_pct),
            (tr("Bump"), b.bump_high_pct - a.bump_high_pct),
        ):
            groups.setdefault((side, round(change, 1)), []).append(corner)
    if not groups:
        return html.escape(tr("No wheel has data in both laps"))

    largest = max(abs(change) for _, change in groups)
    if not largest:
        return (
            f"{html.escape(tr('High speed'))} (B − A) &nbsp; "
            f"{html.escape(tr('No difference at this precision'))}"
        )
    labels = []
    for (side, change), wheels in groups.items():
        if abs(change) != largest:
            continue
        names = " ".join(swatch_html(theme.wheel_color(wheel), wheel) for wheel in wheels)
        # A greater high-speed share is neither a gain nor a loss.
        amount = f"{change:+.1f}".replace("-", "−")
        labels.append(
            f"{names} {html.escape(side)} "
            f"<span style='font-family:\"{theme.current_skin().digits}\"; font-weight:600'>"
            f"{amount} {html.escape(tr('pp'))}</span>"
        )
    title = html.escape(tr("Largest high-speed share difference"))
    heading = f"<span style='color:{theme.current_skin().soft}'>{title} (B − A)</span>"
    return heading + " &nbsp; " + " &nbsp;·&nbsp; ".join(labels)


def histogram_table_html(hist: DamperHistogram, compare: DamperHistogram | None = None) -> str:
    """The figures under a wheel's histogram, as a small table.

    Rows: rebound and bump. One lap: mean speed and the share of the
    samples in the low- and in the high-speed range (the four shares add
    up to 100). Two laps: mean speed and high-speed share of A, of B and
    the difference B − A. A noticeable share of samples with the car
    standing still is mentioned, since those are not part of the
    histogram.
    """
    if hist.bins.size == 0:
        return tr("<i>no data</i>")
    mean = tr("Mean ({unit})").format(unit=_SPEED.unit)
    high = tr("High speed") + " (%)"
    labels = (tr("Rebound"), tr("Bump"))
    blank = f"<td width='22%' style='background-color:{theme.current_skin().tile}'></td>"
    if compare is None or compare.bins.size == 0:
        compare = None
        head = "<tr>" + blank + _th(mean) + _th(tr("Low speed") + " (%)") + _th(high) + "</tr>"
        rows = [
            _row(label, [_td(f"{avg:.1f}"), _td(f"{low_pct:.1f}"), _td(f"{high_pct:.1f}")])
            for label, (avg, low_pct, high_pct) in zip(labels, _sides(hist), strict=True)
        ]
    else:
        letters = _th("A") + _th("B")
        share_delta = _th(f"B − A ({tr('pp')})", difference=True)
        head = (
            f"<tr>{blank}{_th(mean, 3)}{_th(high, 3)}</tr>"
            f"<tr>{blank}{letters}{_th('B − A', difference=True)}{letters}{share_delta}</tr>"
        )
        rows = [
            _row(
                label,
                [
                    _td(f"{a_avg:.1f}"),
                    _td(f"{b_avg:.1f}"),
                    _td(f"{b_avg - a_avg:+.1f}", difference=True),
                    _td(f"{a_high:.1f}"),
                    _td(f"{b_high:.1f}"),
                    _td(f"{b_high - a_high:+.1f}", difference=True),
                ],
            )
            for label, (a_avg, _a_low, a_high), (b_avg, _b_low, b_high) in zip(
                labels, _sides(hist), _sides(compare), strict=True
            )
        ]
    text = (
        "<table width='100%' cellspacing='0' cellpadding='0'>" + head + "".join(rows) + "</table>"
    )
    if max(hist.zero_pct, compare.zero_pct if compare else 0) >= _ZERO_SHARE_WORTH_SHOWING_PCT:
        rest = f"A {hist.zero_pct:.1f} %"
        if compare is not None:
            rest += f" · B {compare.zero_pct:.1f} %"
        text += (
            f"<span style='color:{theme.current_skin().soft}; font-size:9pt'>"
            f"{html.escape(tr('Excluded at 0 mm/s'))} · {rest}</span>"
        )
    return text


def _number(value: float) -> str:
    """A whole number of the speed axis, with a real minus sign."""
    return f"{value:.0f}".replace("-", "−")


class _WheelHistogramPlot(QWidget):
    """One wheel's histogram (share of samples per speed bin) and its figures."""

    def __init__(self, corner: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._corner = corner

        self._plot = pg.PlotWidget(self)
        self._plot.showGrid(x=False, y=True, alpha=0.18)
        self._plot.setMenuEnabled(False)
        self._plot.hideButtons()
        self._plot.setMouseEnabled(x=False, y=False)
        name = {
            "FL": tr("Front left"),
            "FR": tr("Front right"),
            "RL": tr("Rear left"),
            "RR": tr("Rear right"),
        }[corner]
        self._heading = QLabel(f"{corner}   {name}", self)
        # The names of the regions, over the plot and out of the way of the bars.
        self._plot.showAxis("top")
        top = self._plot.getAxis("top")
        # Names only: no line, and no tick under each name.
        top.setStyle(tickLength=0)
        top.setPen(pg.mkPen(None))
        # Two options an older pyqtgraph may not have. Without them a dot
        # stays under each name, and the numbers under the bars at the ends
        # of the speed axis (which reach past the end of the axis) are not drawn.
        with contextlib.suppress(Exception):
            top.setStyle(tickAlpha=0)
        with contextlib.suppress(Exception):
            self._plot.getAxis("bottom").setStyle(hideOverlappingLabels=False)
        for name in ("left", "bottom", "top"):
            axis = self._plot.getAxis(name)
            # Neither a percentage nor mm/s is rescaled ("x0.001").
            axis.enableAutoSIPrefix(False)
        # The titles of the axes in the colour and size of the text (after
        # the pen of the numbers, which would give them its colour).
        label_style = {"color": theme.current_skin().ink, "font-size": "9pt"}
        self._plot.getAxis("left").setLabel(tr("% of samples"), **label_style)
        self._plot.getAxis("bottom").setLabel(
            tr("damper speed ({unit})").format(unit=_SPEED.unit), **label_style
        )
        # Room for the last number of the speed axis, which stands at its very end.
        self._plot.getPlotItem().setContentsMargins(0, 0, 14, 0)
        top.setTicks([[]])

        self._bars: pg.BarGraphItem | None = None
        # The samples beyond the range, one bar at each end.
        self._beyond: pg.BarGraphItem | None = None
        self._low_left: pg.InfiniteLine | None = None
        self._low_right: pg.InfiniteLine | None = None
        # Second-lap overlay (compare mode): its bins and its bars beyond.
        self._compare_curve: pg.PlotDataItem | None = None
        self._compare_beyond: pg.BarGraphItem | None = None
        self._beyond_labels: list[pg.TextItem] = []
        # The exact series drawn, including the two separate overflow bars.
        self.speeds: list[float | str] = []
        self.shares: dict[str, list[float]] = {}

        self._summary = QLabel("—", self)
        self._summary.setTextFormat(Qt.TextFormat.RichText)
        self._summary.setWordWrap(True)
        theme.set_style(
            self._summary,
            f"background:@panel; color:@ink; font-family:'{FONT_FAMILY}';"
            "font-size:10pt; padding:2px 5px;",
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(0)
        layout.addWidget(self._heading)
        layout.addWidget(self._plot, 1)
        layout.addWidget(self._summary)

        self.apply_skin()

    def apply_skin(self) -> None:
        self._color = theme.wheel_color(self._corner)
        style_plot(self._plot)
        self._plot.getAxis("top").setTextPen(theme.current_skin().soft)
        self._heading.setStyleSheet(
            f"background:{theme.current_skin().tile}; color:{theme.current_skin().ink};"
            f"font-family:'{FONT_FAMILY}'; font-size:10pt; font-weight:600;"
            f"border-left:4px solid {self._color}; padding:2px 6px;"
        )

    def _clear(self) -> None:
        self.speeds.clear()
        self.shares.clear()
        for name in (
            "_bars",
            "_beyond",
            "_low_left",
            "_low_right",
            "_compare_curve",
            "_compare_beyond",
        ):
            item = getattr(self, name)
            if item is not None:
                self._plot.removeItem(item)
                setattr(self, name, None)
        for label in self._beyond_labels:
            self._plot.removeItem(label)
        self._beyond_labels = []
        self._plot.getAxis("top").setTicks([[]])
        self._plot.getAxis("bottom").setTicks(None)

    def set_histogram(
        self,
        hist: DamperHistogram,
        compare: DamperHistogram | None = None,
        share_range: tuple[float, float] = (0.0, 1.0),
    ) -> None:
        """Draw ``hist`` (lap A) and, as an outline, ``compare`` (lap B).

        ``share_range`` is the y range, the same for the four wheels.
        """
        self._clear()
        self._summary.setText(histogram_table_html(hist, compare))
        if hist.bins.size == 0:
            return
        if compare is not None and compare.bins.size == 0:
            compare = None

        # Bars: the share of the samples in each bin, in percent. Low-
        # and high-speed bins get two shades of the wheel's colour; no
        # bin straddles the boundary, so a bar has one shade.
        boundary = hist.low_speed_boundary_mps
        width = float(_mm(hist.bin_width_mps))
        light = QColor(self._color).lighter(140).name()
        speeds = _mm(hist.bins)
        heights = own_percent(hist)
        self.shares["A"] = [hist.beyond_rebound_pct, *heights, hist.beyond_bump_pct]
        self._bars = pg.BarGraphItem(
            x=speeds,
            height=heights,
            width=width * 0.9,
            brushes=[self._color if abs(x) > boundary else light for x in hist.bins],
            pen=pg.mkPen(0, 0, 0, 0),
        )
        self._plot.addItem(self._bars)

        # Low-speed boundary markers.
        low = float(_mm(boundary))
        bnd_pen = pg.mkPen(theme.current_skin().soft, width=1.25, style=Qt.PenStyle.DashLine)
        self._low_left = pg.InfiniteLine(pos=-low, angle=90, pen=bnd_pen)
        self._low_right = pg.InfiniteLine(pos=low, angle=90, pen=bnd_pen)
        self._plot.addItem(self._low_left)
        self._plot.addItem(self._low_right)

        # Lap B as a thin stepped outline over the same bins.
        if compare is not None:
            half = compare.bin_width_mps / 2.0
            edges = np.concatenate([compare.bins - half, compare.bins[-1:] + half])
            steps = own_percent(compare)
            self.shares["B"] = [compare.beyond_rebound_pct, *steps, compare.beyond_bump_pct]
            self._compare_curve = pg.PlotDataItem(
                _mm(edges),
                np.concatenate([steps, steps[-1:]]),
                pen=pg.mkPen(_outline_color(), width=1.5, style=Qt.PenStyle.DashLine),
                stepMode="left",
                antialias=True,
            )
            self._compare_curve.setZValue(5)
            self._plot.addItem(self._compare_curve)

        reach = float(_mm(hist.bins[-1])) + width / 2.0
        self._draw_beyond(hist, compare, reach, width, share_range)

        # One x range and one y range for the four wheels.
        edge = reach + (_BEYOND_GAP_BINS + _BEYOND_WIDTH_BINS + 1.0) * width
        self._plot.setXRange(-edge, edge, padding=0)
        self._plot.setYRange(share_range[0], share_range[1], padding=0)
        centre = (reach + low) / 2.0
        self._plot.getAxis("top").setTicks(
            [[(-centre, tr("high rebound")), (0.0, tr("low")), (centre, tr("high bump"))]]
        )
        ticks = self._speed_ticks(reach, width)
        self._plot.getAxis("bottom").setTicks([ticks])
        self.speeds = [ticks[0][1], *speeds, ticks[-1][1]]

    @staticmethod
    def _beyond_centre(reach: float, width: float) -> float:
        return reach + (_BEYOND_GAP_BINS + _BEYOND_WIDTH_BINS / 2.0) * width

    def _speed_ticks(self, reach: float, width: float) -> list[tuple[float, str]]:
        """Round speeds inside the range, and "beyond it" under the two bars apart."""
        count = int((reach - _SPEED_TICK / 2.0) // _SPEED_TICK)
        ticks = [(k * _SPEED_TICK, _number(k * _SPEED_TICK)) for k in range(-count, count + 1)]
        centre = self._beyond_centre(reach, width)
        return [
            (-centre, f"<{_number(-reach)}"),
            *ticks,
            (centre, f">{_number(reach)}"),
        ]

    def _draw_beyond(
        self,
        hist: DamperHistogram,
        compare: DamperHistogram | None,
        reach: float,
        width: float,
        share_range: tuple[float, float],
    ) -> None:
        """The samples faster than the range: a hatched bar at each end, with its share.

        They stand apart from the bins (a gap, another fill) because they
        are not a bin: everything from the last speed of the axis up is
        in them. A bar taller than the scale is cut by it; the number
        says how tall.
        """
        centre = self._beyond_centre(reach, width)
        x = np.array([-centre, centre])
        bar_width = _BEYOND_WIDTH_BINS * width
        shares = np.array([hist.beyond_rebound_pct, hist.beyond_bump_pct])
        self._beyond = pg.BarGraphItem(
            x=x,
            height=shares,
            width=bar_width,
            brush=QBrush(QColor(self._color), Qt.BrushStyle.BDiagPattern),
            pen=pg.mkPen(self._color, width=1),
        )
        self._plot.addItem(self._beyond)
        other = None
        if compare is not None:
            other = np.array([compare.beyond_rebound_pct, compare.beyond_bump_pct])
            self._compare_beyond = pg.BarGraphItem(
                x=x,
                height=other,
                width=bar_width,
                brush=pg.mkBrush(0, 0, 0, 0),
                pen=pg.mkPen(_outline_color(), width=1.5, style=Qt.PenStyle.DashLine),
            )
            self._compare_beyond.setZValue(5)
            self._plot.addItem(self._compare_beyond)

        low, high = share_range
        for side, sign in enumerate((-1.0, 1.0)):
            if other is None:
                text = f"{shares[side]:.1f} %"
                top = float(shares[side])
            else:
                text = f"A {shares[side]:.1f} %\nB {other[side]:.1f} %"
                top = float(max(shares[side], other[side]))
            # Place the text beside the hatching. Anchor it at the same
            # fraction of its height as the bar occupies on screen. Even
            # two lines then stay inside a shallow plot at either extreme.
            fraction = min(1.0, (top - low) / (high - low)) if high > low else 0.0
            label = pg.TextItem(
                text,
                color=theme.current_skin().ink,
                anchor=(0.0 if sign < 0 else 1.0, 1.0 - fraction),
            )
            font = label.textItem.font()
            font.setPointSizeF(max(font.pointSizeF(), 9.0))
            label.setFont(font)
            label.setPos(sign * (centre - bar_width / 2), min(top, high))
            label.setZValue(6)
            self._plot.addItem(label, ignoreBounds=True)
            self._beyond_labels.append(label)


class _WheelGrid(QWidget):
    """Keep the car layout unless the side docks leave room for only one plot."""

    def __init__(self) -> None:
        super().__init__()
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(4)
        self.tiles = {corner: _WheelHistogramPlot(corner, self) for corner, _, _ in _GRID_LAYOUT}
        self._columns = 0
        self._arrange(2)

    def _arrange(self, columns: int) -> None:
        if self._columns == columns:
            return
        self._columns = columns
        for i, (corner, row, col) in enumerate(_GRID_LAYOUT):
            tile = self.tiles[corner]
            self._grid.removeWidget(tile)
            self._grid.addWidget(tile, row if columns == 2 else i, col if columns == 2 else 0)
        # A stacked plot has room for a longer vertical axis title. Keep all
        # four wheels on screen together when the two-column grid fits.
        height = _MIN_WHEEL_HEIGHT + (16 if columns == 1 else 0)
        self.setMinimumSize(_MIN_WHEEL_WIDTH, (4 // columns) * height)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._arrange(2 if event.size().width() >= 2 * _MIN_WHEEL_WIDTH + 4 else 1)


class DampersTab(QWidget):
    """Per-wheel damper velocity histograms for the first selected lap."""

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
        self._low_speed_mps = DEFAULT_LOW_SPEED_MPS
        self._bin_width_mps = DEFAULT_BIN_WIDTH_MPS
        self._max_abs_mps = DEFAULT_MAX_ABS_MPS

        # Toolbar: low-speed boundary spinbox.
        toolbar = QToolBar(self)
        toolbar.addWidget(QLabel(tr("Low-speed boundary: ")))
        self._lo_spin = QDoubleSpinBox(self)
        self._lo_spin.setSuffix(f" {_SPEED.unit}")
        self._lo_spin.setDecimals(0)
        self._lo_spin.setRange(5, 100)
        self._lo_spin.setSingleStep(5)
        self._lo_spin.setValue(float(_mm(self._low_speed_mps)))
        self._lo_spin.valueChanged.connect(self._on_lo_changed)
        toolbar.addWidget(self._lo_spin)
        # Keep the comparison outside the toolbar so it can wrap beside the controls.
        self._comparison = QLabel("", self)
        self._comparison.setTextFormat(Qt.TextFormat.RichText)
        self._comparison.setWordWrap(True)
        self._comparison.setAlignment(Qt.AlignmentFlag.AlignCenter)
        theme.set_style(
            self._comparison,
            f"color:@ink; font-family:'{FONT_FAMILY}'; font-size:10pt; padding:2px 6px;",
        )
        self._comparison.hide()
        # Which lap is which: the filled bars and the outline, by name.
        self._legend = QLabel("", self)
        self._legend.setTextFormat(Qt.TextFormat.RichText)
        self._legend.setWordWrap(True)
        theme.set_style(self._legend, "color:@ink; padding:1px 6px; font-size:10pt;")
        self._legend.hide()
        # What there is to say about the selection has a line of its own: a
        # toolbar hides the widgets that do not fit, and file names rarely do.
        self._caption = QLabel(tr("No lap loaded."), self)
        self._caption.setWordWrap(True)
        self._caption.setTextFormat(Qt.TextFormat.PlainText)
        theme.set_style(self._caption, "color:@ink; padding:0 6px;")

        # Grid of four histogram tiles, layout matches driver's view.
        grid_widget = _WheelGrid()
        self._tiles = grid_widget.tiles
        self._histograms: dict[str, tuple[DamperHistogram, DamperHistogram | None]] = {}
        theme.on_skin_change(self._apply_skin)
        scroll = QScrollArea(self)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setWidget(grid_widget)

        controls = QHBoxLayout()
        controls.addWidget(toolbar)
        controls.addWidget(self._comparison, 1)
        controls.addWidget(InfoButton(tr("Dampers"), session_help(tr("Dampers"))))
        add_table_exports(
            controls,
            tr("Damper velocity (4 wheels)"),
            grid_widget,
            self._export_table,
            self._export_laps,
            legend=self._legend,
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)
        layout.addLayout(controls)
        layout.addWidget(self._legend)
        layout.addWidget(self._caption)
        layout.addWidget(scroll, 1)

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
            self._set_caption(tr("No lap loaded."))
            self._legend.hide()
            self._clear_tiles()
            return
        # Request the first two laps (A and optional B for compare).
        for path in paths[:2]:
            if path not in self._loaded:
                self._loader.request(path)
        self._refresh()

    def _on_lap_loaded(self, path: Path, lap: LapTelemetry) -> None:
        if path not in self._requested:
            return
        self._failed.pop(path, None)
        # Keep references delivered for the rest of the stint so reordering
        # can promote a lap to A or B without another disk read.
        self._loaded[path] = lap
        if path in self._requested[:2]:
            self._refresh()

    def _on_lap_failed(self, path: Path, message: str) -> None:
        self._loaded.pop(path, None)
        if path not in self._requested[:2]:
            return
        self._failed[path] = message
        self._refresh()

    def _on_lo_changed(self, shown: float) -> None:
        self._low_speed_mps = float(shown) / _SPEED.factor
        self._refresh()

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _export_laps(self) -> list[LapTelemetry]:
        if self._legend.isHidden():
            return []
        return [self._loaded[path] for path in self._requested[:2] if path in self._loaded]

    def _export_table(self) -> pd.DataFrame:
        """One shared speed axis and one column per visible wheel and lap."""
        columns: dict[str, object] = {}
        for letter in ("A", "B"):
            for corner, tile in self._tiles.items():
                if letter not in tile.shares:
                    continue
                if not columns:
                    columns[tr("damper speed ({unit})").format(unit=_SPEED.unit)] = tile.speeds
                    boundary = tr("Low-speed boundary: ").rstrip(": ")
                    columns[f"{boundary} ({_SPEED.unit})"] = self._lo_spin.value()
                columns[f"{letter} · {corner} · {tr('% of samples')}"] = tile.shares[letter]
        return pd.DataFrame(columns)

    def _histogram(self, lap: LapTelemetry | None, corner: str) -> DamperHistogram:
        """The histogram of one wheel of ``lap``; empty when it has no data."""
        column = f"wheel_{corner}_susp_speed_mps"
        speeds: np.ndarray = np.zeros(0)
        if lap is not None and column in lap.enriched.columns:
            speeds = lap.enriched[column].to_numpy(dtype=float)
        return damper_histogram(
            speeds,
            low_speed_mps=self._low_speed_mps,
            bin_width_mps=self._bin_width_mps,
            max_abs_mps=self._max_abs_mps,
        )

    def _set_caption(self, text: str) -> None:
        """The line of the messages; it takes no room when there is none."""
        self._caption.setText(text)
        self._caption.setVisible(bool(text))

    def _apply_skin(self) -> None:
        for tile in self._tiles.values():
            tile.apply_skin()
        laps = self._export_laps()
        if laps and self._histograms:
            self._draw_histograms(laps[0], laps[1] if len(laps) > 1 else None)

    def _clear_tiles(self) -> None:
        self._histograms = {}
        self._comparison.clear()
        self._comparison.hide()
        for corner, tile in self._tiles.items():
            tile.set_histogram(self._histogram(None, corner))

    def _show_no_lap(self, path: Path, error: str | None) -> None:
        """Lap A is not there to draw: it is loading, or it failed.

        Either way the histograms of the previous lap do not belong
        under its name.
        """
        self._clear_tiles()
        self._legend.hide()
        if error is None:
            self._set_caption(tr("Loading {name}…").format(name=path.name))
        else:
            self._set_caption(
                tr("Failed to load {name}: {error}").format(name=path.name, error=error)
            )

    def _refresh(self) -> None:
        if not self._requested:
            return
        first = self._requested[0]
        lap = self._loaded.get(first)
        if lap is None:
            self._show_no_lap(first, self._failed.get(first))
            return
        # Optional compare lap.
        compare_path: Path | None = self._requested[1] if len(self._requested) >= 2 else None
        compare_lap = self._loaded.get(compare_path) if compare_path else None
        try:
            histograms = {
                corner: (
                    self._histogram(lap, corner),
                    self._histogram(compare_lap, corner) if compare_lap else None,
                )
                for corner in self._tiles
            }
        except Exception as exc:
            # A lap whose derived channels cannot be computed is a lap
            # that failed to load, as far as this tab is concerned.
            LOG.warning("no damper histograms for %s", first.name, exc_info=True)
            self._show_no_lap(first, str(exc) or type(exc).__name__)
            return
        self._histograms = histograms
        self._draw_histograms(lap, compare_lap)

    def _draw_histograms(self, lap: LapTelemetry, compare_lap: LapTelemetry | None) -> None:
        # Keep the binned samples across a skin switch, including the scale.
        histograms = self._histograms
        # One scale for the four wheels and both laps.
        share_range = shared_share_range(
            [hist for pair in histograms.values() for hist in pair if hist is not None]
        )
        for corner, (hist, compare_hist) in histograms.items():
            self._tiles[corner].set_histogram(hist, compare_hist, share_range)
        self._legend.setText(self._legend_html(lap, compare_lap))
        self._legend.show()
        self._comparison.setText(_high_speed_comparison(histograms) if compare_lap else "")
        self._comparison.setVisible(compare_lap is not None)
        self._set_caption(self._caption_text(histograms))

    @staticmethod
    def _legend_html(lap: LapTelemetry, compare_lap: LapTelemetry | None) -> str:
        """Filled bars: lap A, by its name. Outline: lap B, by its name."""
        names = lap_display_names([lap, compare_lap] if compare_lap is not None else [lap])
        # This tab compares the first two selected laps. A fixed reference on
        # the analysis charts need not be either one of them.
        role = tr(" (baseline)") if compare_lap is not None else ""
        entries = [swatch_html(theme.current_skin().soft, f"{tr('Bars')} A: {names[0]}{role}")]
        if compare_lap is not None:
            name = html.escape(names[1] + tr(" (compared)"))
            entries.append(
                f"<span style='color:{_outline_color()}'>–&nbsp;–</span>&nbsp;"
                f"{html.escape(tr('Outline'))} B: {name}"
            )
        return " &nbsp;&nbsp; ".join(entries)

    def _caption_text(
        self, histograms: dict[str, tuple[DamperHistogram, DamperHistogram | None]]
    ) -> str:
        """What is missing of the selection; nothing when all of it is drawn."""
        parts: list[str] = []
        if len(self._requested) > 2:
            parts.append(tr("Showing the first two selected laps"))
        for index, path in enumerate(self._requested[:2]):
            if path not in self._loaded:
                if path in self._failed:
                    parts.append(
                        tr("B could not be loaded: {name} ({error})").format(
                            name=path.name, error=self._failed[path]
                        )
                    )
                continue
            missing = []
            for corner, pair in histograms.items():
                hist = pair[index]
                if hist is None or not hist.samples:
                    missing.append(corner)
            if missing:
                parts.append(
                    tr("{name} — missing damper data for: {wheels}").format(
                        name=path.name, wheels=", ".join(missing)
                    )
                )
        return "  │  ".join(parts)


__all__ = ["DampersTab", "histogram_table_html", "own_percent", "shared_share_range"]
