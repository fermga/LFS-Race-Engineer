"""XY scatter of two channels, one cloud per lap (e.g. the G-G diagram).

The first channel goes on the horizontal axis, the second on the
vertical one. Laps keep the colour they have everywhere else in the
Studio (:func:`theme.trace_color` by lap position).

Units and ranges are those of :mod:`lfs_telemetry.telemetry.display`:
accelerations in g on axes centred on zero, and so on. When both axes
are in the same unit one unit is the same length both ways, so a circle
stays a circle; when that unit is g the plot also draws the circles of
0.5 g, 1 g, 1.5 g… to read the size of the cloud against.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import pandas as pd
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QPen
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...telemetry import LapTelemetry
from ...telemetry.display import axis_range, display_for
from .. import theme
from ..chart_theme import style_plot
from ..i18n import channel_label
from .lap_legend import lap_display_names

# A scatter needs far fewer points than a trace to show the shape of the
# cloud, and every point is a separate symbol to paint: thin each lap to
# at most this many, evenly spaced in time.
MAX_POINTS_PER_LAP = 4000


#: Circles of the G-G diagram: one every this many g.
G_RING_STEP = 0.5
#: Widest a plot with one scale on both axes gets, as a multiple of its
#: height: wider than this is empty margin either side of the cloud.
_SQUARE_MAX_ASPECT = 1.35
_WIDGET_MAX = 16_777_215


def _axis_label(column: str) -> str:
    unit = display_for(column).unit
    label = channel_label(column)
    return f"{label} [{unit}]" if unit else label


class XYScatterPanel(QWidget):
    """Scatter plot of ``channels[1]`` against ``channels[0]`` for every lap."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._laps: list[LapTelemetry] = []
        self._channels: list[str] = []
        self._items: list[pg.ScatterPlotItem] = []
        self._rings: list[pg.PlotDataItem] = []
        self._lap_indices: list[int] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._plot = pg.PlotWidget(self, enableMenu=False)
        self._plot.setMinimumHeight(180)
        self._plot.showGrid(x=True, y=True, alpha=0.25)
        self._plot.hideButtons()
        style_plot(self._plot)
        theme.on_skin_change(self._apply_skin)
        layout.addWidget(self._plot)
        layout.setAlignment(self._plot, Qt.AlignmentFlag.AlignHCenter)
        self._square = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_laps(self, laps: Sequence[LapTelemetry]) -> None:
        if len(laps) == len(self._laps) and all(
            a is b for a, b in zip(laps, self._laps, strict=True)
        ):
            return
        self._laps = list(laps)
        self._rebuild()

    def set_channels(self, channels: Sequence[str]) -> None:
        if list(channels) == self._channels:
            return
        self._channels = list(channels)
        self._rebuild()

    def channels(self) -> list[str]:
        return list(self._channels)

    def lap_frames(self) -> list[tuple[LapTelemetry, pd.DataFrame]]:
        """Per lap, the finite ``(x, y)`` samples as a two-column frame.

        Full resolution (the thinning only applies to what is painted);
        laps that lack one of the two channels are left out.
        """
        if len(self._channels) < 2:
            return []
        x_col, y_col = self._channels[0], self._channels[1]
        out: list[tuple[LapTelemetry, pd.DataFrame]] = []
        for lap in self._laps:
            xy = self._lap_xy(lap, x_col, y_col)
            if xy is None:
                continue
            out.append((lap, pd.DataFrame({x_col: xy[0], y_col: xy[1]})))
        return out

    def frame(self) -> pd.DataFrame:
        """Every plotted sample as a table: ``lap``, then the two channels."""
        frames = []
        names = lap_display_names(self._laps)
        for lap, xy in self.lap_frames():
            index = next(i for i, candidate in enumerate(self._laps) if candidate is lap)
            xy.insert(0, "lap", names[index])
            frames.append(xy)
        if not frames:
            return pd.DataFrame(columns=["lap", *self._channels[:2]])
        return pd.concat(frames, ignore_index=True)

    def point_counts(self) -> list[int]:
        """Number of points painted per scatter item (one item per lap)."""
        return [int(item.data.size) for item in self._items]

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit_plot()

    def _fit_plot(self) -> None:
        """A plot with one scale on both axes stays near square, centred."""
        if self._square:
            self._plot.setFixedWidth(
                min(self.width(), int(max(self.height(), 180) * _SQUARE_MAX_ASPECT))
            )
        else:
            self._plot.setMinimumWidth(0)
            self._plot.setMaximumWidth(_WIDGET_MAX)

    def ring_radii(self) -> list[float]:
        """Radii of the reference circles drawn (g); empty outside a G-G diagram."""
        return [float(ring.opts["name"]) for ring in self._rings]

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    @staticmethod
    def _lap_xy(lap: LapTelemetry, x_col: str, y_col: str) -> tuple[np.ndarray, np.ndarray] | None:
        df = lap.enriched
        if x_col not in df.columns or y_col not in df.columns:
            return None
        try:
            x = df[x_col].to_numpy(dtype=float)
            y = df[y_col].to_numpy(dtype=float)
        except (TypeError, ValueError):
            return None  # not a numeric channel
        mask = np.isfinite(x) & np.isfinite(y)
        if not mask.any():
            return None
        return x[mask], y[mask]

    @staticmethod
    def _lap_brush(lap_index: int) -> QBrush:
        color = QColor(theme.trace_color(lap_index))
        color.setAlpha(150)
        return pg.mkBrush(color)

    @staticmethod
    def _ring_pen(radius: float) -> QPen:
        whole = abs(radius - round(radius)) < 1e-9
        return pg.mkPen(theme.current_skin().line, width=1.2 if whole else 0.8)

    def _apply_skin(self) -> None:
        style_plot(self._plot)
        for item, index in zip(self._items, self._lap_indices, strict=True):
            item.setBrush(self._lap_brush(index))
        for ring in self._rings:
            ring.setPen(self._ring_pen(float(ring.opts["name"])))

    def _rebuild(self) -> None:
        plot = self._plot
        for item in (*self._items, *self._rings):
            plot.removeItem(item)
        self._items = []
        self._lap_indices.clear()
        self._rings = []
        if len(self._channels) < 2:
            plot.setLabel("bottom", "")
            plot.setLabel("left", "")
            self._square = False
            self._fit_plot()
            return
        x_col, y_col = self._channels[0], self._channels[1]
        x_display, y_display = display_for(x_col), display_for(y_col)
        plot.setLabel("bottom", _axis_label(x_col), color=theme.current_skin().ink)
        plot.setLabel("left", _axis_label(y_col), color=theme.current_skin().ink)
        # Same unit on both axes (accelerations in a G-G diagram): keep
        # one unit the same length both ways so a circle stays a circle.
        same_unit = bool(x_display.unit) and x_display.unit == y_display.unit
        plot.setAspectLocked(same_unit)
        self._square = same_unit
        self._fit_plot()

        x_series: list[tuple[str, np.ndarray]] = []
        y_series: list[tuple[str, np.ndarray]] = []
        for lap_idx, lap in enumerate(self._laps):
            xy = self._lap_xy(lap, x_col, y_col)
            if xy is None:
                continue
            x_series.append((x_col, xy[0]))
            y_series.append((y_col, xy[1]))
            x, y = x_display.shown(xy[0]), y_display.shown(xy[1])
            step = max(1, math.ceil(x.size / MAX_POINTS_PER_LAP))
            item = pg.ScatterPlotItem(
                x=x[::step],
                y=y[::step],
                size=3,
                pen=None,
                brush=self._lap_brush(lap_idx),
                pxMode=True,
            )
            plot.addItem(item)
            self._items.append(item)
            self._lap_indices.append(lap_idx)
        if not self._items:
            return
        x_range, y_range = axis_range(x_series), axis_range(y_series)
        if x_range is None or y_range is None:
            plot.getViewBox().autoRange()
            return
        if same_unit:
            # One scale for both: the wider of the two, on each axis.
            reach = max(abs(v) for v in (*x_range, *y_range))
            if x_display.symmetric and y_display.symmetric:
                x_range = y_range = (-reach, reach)
            if x_display.unit == "g":
                self._draw_g_rings(reach)
        plot.getViewBox().setRange(xRange=x_range, yRange=y_range, padding=0.03)

    def _draw_g_rings(self, reach: float) -> None:
        """Circles of constant total acceleration, under the points."""
        angle = np.linspace(0.0, 2.0 * math.pi, 181)
        radius = G_RING_STEP
        while radius <= reach + 1e-9:
            ring = pg.PlotDataItem(
                radius * np.cos(angle),
                radius * np.sin(angle),
                pen=self._ring_pen(radius),
                name=f"{radius:g}",
            )
            ring.setZValue(-5)
            self._plot.addItem(ring, ignoreBounds=True)
            self._rings.append(ring)
            radius += G_RING_STEP


__all__ = ["MAX_POINTS_PER_LAP", "XYScatterPanel"]
