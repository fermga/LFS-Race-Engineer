"""XY scatter of two channels, one cloud per lap (e.g. the G-G diagram).

The first channel goes on the horizontal axis, the second on the
vertical one. Laps keep the colour they have everywhere else in the
Studio (:func:`theme.trace_color` by lap position).
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import pandas as pd
import pyqtgraph as pg
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...telemetry import LapTelemetry, channel_info
from ..i18n import channel_label
from ..theme import PANEL_COLOR, TEXT_COLOR, trace_color
from .lap_legend import lap_display_name

# A scatter needs far fewer points than a trace to show the shape of the
# cloud, and every point is a separate symbol to paint: thin each lap to
# at most this many, evenly spaced in time.
MAX_POINTS_PER_LAP = 4000


def _axis_label(column: str) -> str:
    info = channel_info(column)
    label = channel_label(column)
    return f"{label} [{info.units}]" if info.units else label


class XYScatterPanel(QWidget):
    """Scatter plot of ``channels[1]`` against ``channels[0]`` for every lap."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._laps: list[LapTelemetry] = []
        self._channels: list[str] = []
        self._items: list[pg.ScatterPlotItem] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._plot = pg.PlotWidget(self, enableMenu=False)
        self._plot.setBackground(PANEL_COLOR)
        self._plot.setMinimumHeight(180)
        self._plot.showGrid(x=True, y=True, alpha=0.25)
        self._plot.hideButtons()
        for name in ("left", "bottom"):
            self._plot.getPlotItem().getAxis(name).setTextPen(TEXT_COLOR)
        layout.addWidget(self._plot)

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
        for lap, xy in self.lap_frames():
            index = next(i for i, candidate in enumerate(self._laps) if candidate is lap)
            xy.insert(0, "lap", lap_display_name(lap, index))
            frames.append(xy)
        if not frames:
            return pd.DataFrame(columns=["lap", *self._channels[:2]])
        return pd.concat(frames, ignore_index=True)

    def point_counts(self) -> list[int]:
        """Number of points painted per scatter item (one item per lap)."""
        return [int(item.data.size) for item in self._items]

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

    def _rebuild(self) -> None:
        plot = self._plot
        for item in self._items:
            plot.removeItem(item)
        self._items = []
        if len(self._channels) < 2:
            plot.setLabel("bottom", "")
            plot.setLabel("left", "")
            return
        x_col, y_col = self._channels[0], self._channels[1]
        plot.setLabel("bottom", _axis_label(x_col), color=TEXT_COLOR)
        plot.setLabel("left", _axis_label(y_col), color=TEXT_COLOR)
        # Same unit on both axes (accelerations in a G-G diagram): keep
        # one unit the same length both ways so a circle stays a circle.
        x_units = channel_info(x_col).units
        plot.setAspectLocked(bool(x_units) and x_units == channel_info(y_col).units)

        for lap_idx, lap in enumerate(self._laps):
            xy = self._lap_xy(lap, x_col, y_col)
            if xy is None:
                continue
            x, y = xy
            step = max(1, math.ceil(x.size / MAX_POINTS_PER_LAP))
            color = QColor(trace_color(lap_idx))
            color.setAlpha(150)
            item = pg.ScatterPlotItem(
                x=x[::step],
                y=y[::step],
                size=3,
                pen=None,
                brush=pg.mkBrush(color),
                pxMode=True,
            )
            plot.addItem(item)
            self._items.append(item)
        if self._items:
            plot.getViewBox().autoRange()


__all__ = ["MAX_POINTS_PER_LAP", "XYScatterPanel"]
