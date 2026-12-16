"""Dampers tab — bump/rebound × low/high-speed histogram per wheel.

For the first selected lap this tab plots a damper-velocity histogram
per wheel and prints the figures a setup engineer reads from it:

* the average speed in rebound and in bump (mm/s),
* the share of the samples in each of the four quadrants: low- and
  high-speed rebound, low- and high-speed bump.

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

The low-speed boundary defaults to ``DEFAULT_LOW_SPEED_MPS`` (25 mm/s),
the conventional split between chassis pitch/roll work and bump/kerb
work used by MoTeC, AIM RaceStudio and Cosworth Pi. It can be changed in
the toolbar to match the convention of a team.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QGridLayout,
    QLabel,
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
from ..i18n import tr
from ..models import LapLoader
from ..signals import SignalBus
from ..theme import (
    COMPARE_OUTLINE_COLOR,
    MUTED_COLOR,
    PANEL_COLOR,
    TEXT_COLOR,
)
from ..theme import (
    WHEEL_COLORS as _WHEEL_COLORS,
)
from ..theme import (
    WHEEL_GRID_LAYOUT as _GRID_LAYOUT,
)

# The histogram works in m/s; everything on screen is in mm/s.
_MM = 1000.0
# A capture always starts with one zero sample; a share of standing
# samples below this is not worth a line of text.
_ZERO_SHARE_WORTH_SHOWING_PCT = 0.05


def _quadrants_text(hist: DamperHistogram) -> tuple[str, str]:
    """``(rebound, bump)`` texts of one histogram: average and both shares."""
    rebound = tr(
        "Rebound: avg <b>{avg:.1f}</b> mm/s · low <b>{low:.1f}</b> % · high <b>{high:.1f}</b> %"
    ).format(
        avg=hist.rebound_avg_mps * _MM,
        low=hist.rebound_low_pct,
        high=hist.rebound_high_pct,
    )
    bump = tr(
        "Bump: avg <b>{avg:.1f}</b> mm/s · low <b>{low:.1f}</b> % · high <b>{high:.1f}</b> %"
    ).format(
        avg=hist.bump_avg_mps * _MM,
        low=hist.bump_low_pct,
        high=hist.bump_high_pct,
    )
    return rebound, bump


def _compare_text(side: str, a_avg: float, a_high: float, b_avg: float, b_high: float) -> str:
    """One side (rebound or bump) of lap A against lap B."""
    return tr(
        "{side} — A: avg <b>{a_avg:.1f}</b> mm/s, high <b>{a_high:.1f}</b> % "
        "│ B: avg <b>{b_avg:.1f}</b> mm/s, high <b>{b_high:.1f}</b> % "
        "(<i>Δ {d_avg:+.1f} mm/s, {d_high:+.1f} %</i>)"
    ).format(
        side=side,
        a_avg=a_avg * _MM,
        a_high=a_high,
        b_avg=b_avg * _MM,
        b_high=b_high,
        d_avg=(b_avg - a_avg) * _MM,
        d_high=b_high - a_high,
    )


def histogram_summary_html(hist: DamperHistogram, compare: DamperHistogram | None = None) -> str:
    """The figures printed under a wheel's histogram.

    One lap: average speed and low/high-speed share of each side (the
    four shares add up to 100). Two laps: average and high-speed share
    of A and of B, with the difference B − A. A noticeable share of
    samples with the car standing still is mentioned, since those are
    not part of the histogram.
    """
    if hist.bins.size == 0:
        return tr("<i>no data</i>")
    if compare is None or compare.bins.size == 0:
        lines = list(_quadrants_text(hist))
    else:
        lines = [
            _compare_text(
                tr("Rebound"),
                hist.rebound_avg_mps,
                hist.rebound_high_pct,
                compare.rebound_avg_mps,
                compare.rebound_high_pct,
            ),
            _compare_text(
                tr("Bump"),
                hist.bump_avg_mps,
                hist.bump_high_pct,
                compare.bump_avg_mps,
                compare.bump_high_pct,
            ),
        ]
    if hist.zero_pct >= _ZERO_SHARE_WORTH_SHOWING_PCT:
        lines.append(
            tr("Standing still: {pct:.1f} % of the samples (not in the histogram)").format(
                pct=hist.zero_pct
            )
        )
    return "<span style='color:#cfd6dd'>" + "<br/>".join(lines) + "</span>"


class _WheelHistogramPlot(QWidget):
    """One wheel's histogram (share of samples per speed bin) and its figures."""

    def __init__(self, corner: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._corner = corner
        color = _WHEEL_COLORS[corner]

        self._plot = pg.PlotWidget(self)
        self._plot.setBackground(PANEL_COLOR)
        self._plot.showGrid(x=False, y=True, alpha=0.18)
        self._plot.setMenuEnabled(False)
        self._plot.hideButtons()
        self._plot.setMouseEnabled(x=False, y=False)
        self._plot.setTitle(
            tr("Damper velocity {corner}").format(corner=corner),
            color=TEXT_COLOR,
            size="9pt",
        )
        self._plot.getAxis("left").setLabel(
            tr("% of samples"),
            color=MUTED_COLOR,
        )
        self._plot.getAxis("bottom").setLabel(
            tr("← rebound  ·  damper speed [mm/s]  ·  bump →"),
            color=MUTED_COLOR,
        )
        for ax in ("left", "bottom"):
            self._plot.getAxis(ax).setTextPen(MUTED_COLOR)

        self._bars: pg.BarGraphItem | None = None
        self._low_left: pg.InfiniteLine | None = None
        self._low_right: pg.InfiniteLine | None = None
        # Second-lap overlay (compare mode).
        self._compare_curve: pg.PlotDataItem | None = None

        self._summary = QLabel("—", self)
        self._summary.setTextFormat(Qt.TextFormat.RichText)
        self._summary.setWordWrap(True)
        self._summary.setStyleSheet(f"color:{TEXT_COLOR}; padding:2px 6px;")
        self._color = color

        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)
        layout.addWidget(self._plot, 1)
        layout.addWidget(self._summary)

    def _clear(self) -> None:
        for name in ("_bars", "_low_left", "_low_right", "_compare_curve"):
            item = getattr(self, name)
            if item is not None:
                self._plot.removeItem(item)
                setattr(self, name, None)

    def set_histogram(
        self,
        hist: DamperHistogram,
        compare: DamperHistogram | None = None,
    ) -> None:
        """Draw ``hist`` (lap A) and, as an outline, ``compare`` (lap B)."""
        self._clear()
        self._summary.setText(histogram_summary_html(hist, compare))
        if hist.bins.size == 0:
            return
        if compare is not None and compare.bins.size == 0:
            compare = None

        # Bars: the share of the samples in each bin, in percent. Low-
        # and high-speed bins get two shades of the wheel's colour; no
        # bin straddles the boundary, so a bar has one shade.
        boundary = hist.low_speed_boundary_mps
        light = QColor(self._color).lighter(140).name()
        self._bars = pg.BarGraphItem(
            x=hist.bins * _MM,
            height=hist.percent,
            width=hist.bin_width_mps * _MM * 0.9,
            brushes=[self._color if abs(x) > boundary else light for x in hist.bins],
            pen=pg.mkPen(0, 0, 0, 0),
        )
        self._plot.addItem(self._bars)

        # Low-speed boundary markers.
        bnd_pen = pg.mkPen(MUTED_COLOR, width=1, style=Qt.PenStyle.DashLine)
        self._low_left = pg.InfiniteLine(pos=-boundary * _MM, angle=90, pen=bnd_pen)
        self._low_right = pg.InfiniteLine(pos=boundary * _MM, angle=90, pen=bnd_pen)
        self._plot.addItem(self._low_left)
        self._plot.addItem(self._low_right)

        # Lap B as a thin stepped outline over the same bins.
        if compare is not None:
            half = compare.bin_width_mps / 2.0
            edges = np.concatenate([compare.bins - half, compare.bins[-1:] + half])
            self._compare_curve = pg.PlotDataItem(
                edges * _MM,
                np.concatenate([compare.percent, compare.percent[-1:]]),
                pen=pg.mkPen(COMPARE_OUTLINE_COLOR, width=1.5, style=Qt.PenStyle.DashLine),
                stepMode="left",
                antialias=True,
            )
            self._compare_curve.setZValue(5)
            self._plot.addItem(self._compare_curve)

        # Tighten ranges so the histogram fills the plot.
        top = float(hist.percent.max())
        if compare is not None:
            top = max(top, float(compare.percent.max()))
        self._plot.setYRange(0, top * 1.10, padding=0)
        reach = (float(hist.bins[-1]) + hist.bin_width_mps / 2.0) * _MM
        self._plot.setXRange(-reach, reach, padding=0)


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
        self._low_speed_mps = DEFAULT_LOW_SPEED_MPS
        self._bin_width_mps = DEFAULT_BIN_WIDTH_MPS
        self._max_abs_mps = DEFAULT_MAX_ABS_MPS

        # Toolbar: low-speed boundary spinbox.
        toolbar = QToolBar(self)
        toolbar.addWidget(QLabel(tr("Low-speed boundary: ")))
        self._lo_spin = QDoubleSpinBox(self)
        self._lo_spin.setSuffix(" mm/s")
        self._lo_spin.setDecimals(0)
        self._lo_spin.setRange(5, 100)
        self._lo_spin.setSingleStep(5)
        self._lo_spin.setValue(self._low_speed_mps * _MM)
        self._lo_spin.valueChanged.connect(self._on_lo_changed)
        toolbar.addWidget(self._lo_spin)
        # The caption has a line of its own: a toolbar hides the widgets
        # that do not fit, and two capture file names rarely do.
        self._caption = QLabel(tr("No lap loaded."), self)
        self._caption.setWordWrap(True)
        self._caption.setTextFormat(Qt.TextFormat.PlainText)
        self._caption.setStyleSheet(f"color:{MUTED_COLOR}; padding:0 6px;")

        # Grid of four histogram tiles, layout matches driver's view.
        self._tiles: dict[str, _WheelHistogramPlot] = {}
        grid_widget = QWidget(self)
        grid = QGridLayout(grid_widget)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(4)
        for corner, row, col in _GRID_LAYOUT:
            tile = _WheelHistogramPlot(corner, grid_widget)
            self._tiles[corner] = tile
            grid.addWidget(tile, row, col)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)
        layout.addWidget(toolbar)
        layout.addWidget(self._caption)
        layout.addWidget(grid_widget, 1)

        # Wiring
        signals.laps_selected.connect(self._on_laps_selected)
        loader.lap_loaded.connect(self._on_lap_loaded)

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _on_laps_selected(self, paths: list[Path]) -> None:
        self._requested = list(paths)
        keep = set(paths)
        self._loaded = {p: lap for p, lap in self._loaded.items() if p in keep}
        if not paths:
            self._caption.setText(tr("No lap loaded."))
            self._clear_tiles()
            return
        # Request the first two laps (A and optional B for compare).
        for path in paths[:2]:
            if path not in self._loaded:
                self._caption.setText(
                    tr("Loading {name}…").format(name=path.name),
                )
                self._loader.request(path)
        if paths[0] in self._loaded:
            self._refresh()
        else:
            # The histograms of the previous lap must not stay on screen
            # under the name of the one being loaded.
            self._clear_tiles()

    def _on_lap_loaded(self, path: Path, lap: LapTelemetry) -> None:
        if path not in self._requested:
            return
        self._loaded[path] = lap
        # Refresh once the primary (A) lap is loaded; refresh again if B
        # arrives later so its overlay appears.
        if self._requested and self._requested[0] in self._loaded:
            self._refresh()

    def _on_lo_changed(self, mm_per_s: float) -> None:
        self._low_speed_mps = float(mm_per_s) / _MM
        self._refresh()

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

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

    def _clear_tiles(self) -> None:
        for corner, tile in self._tiles.items():
            tile.set_histogram(self._histogram(None, corner))

    def _refresh(self) -> None:
        if not self._requested:
            return
        first = self._requested[0]
        lap = self._loaded.get(first)
        if lap is None:
            return
        # Optional compare lap.
        compare_path: Path | None = self._requested[1] if len(self._requested) >= 2 else None
        compare_lap = self._loaded.get(compare_path) if compare_path else None
        missing = []
        for corner, tile in self._tiles.items():
            hist = self._histogram(lap, corner)
            if hist.bins.size == 0:
                # No channel, no value, or a damper that never moved: the
                # tile says "no data" instead of keeping the last lap's bars.
                missing.append(corner)
            compare_hist = self._histogram(compare_lap, corner) if compare_lap else None
            tile.set_histogram(hist, compare=compare_hist)
        if missing:
            self._caption.setText(
                tr("{name} — missing damper data for: {wheels}").format(
                    name=first.name,
                    wheels=", ".join(missing),
                ),
            )
        else:
            base = tr(
                "{name} — low-speed ±{boundary:.0f} mm/s",
            ).format(
                name=first.name,
                boundary=self._low_speed_mps * _MM,
            )
            if compare_lap is not None and compare_path is not None:
                base += tr("  │  compare B: {name}").format(
                    name=compare_path.name,
                )
            self._caption.setText(base)


__all__ = ["DampersTab", "histogram_summary_html"]
