"""One quantity on the four wheels, laid out like the car.

Four traces of four wheels in one plot, times the laps being compared,
are a tangle. Here each wheel has its own small plot, placed where the
wheel is on the car seen from above with the front up (front left, front
right, rear left, rear right); the laps keep their colours in each of
them, and the four plots are on one scale, so "the front left works
harder than the rear right" is read by eye.

The grid behaves as one chart towards its owner: one x-range, one cursor,
the same signals as :class:`MultiChannelChart`.
"""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGridLayout, QWidget

from ...telemetry import LapTelemetry
from ..theme import WHEEL_GRID_LAYOUT
from .multi_chart import MultiChannelChart


class WheelGridChart(QWidget):
    """A 2x2 grid of single-channel charts, one per wheel, moving as one.

    ``family`` is the column name with the wheel written as ``*``
    (``"wheel_*_slip_ratio"``, ``"friction_use_*"``).
    """

    cursor_moved = Signal(float)
    cursor_left = Signal()
    x_range_changed = Signal(float, float)
    zoom_reset = Signal()
    clicked = Signal()

    def __init__(
        self, family: str, parent: QWidget | None = None, *, analysis: bool = False
    ) -> None:
        super().__init__(parent)
        if "*" not in family:
            raise ValueError(f"a wheel family has the wheel written as '*': {family!r}")
        self._family = family
        self._charts: dict[str, MultiChannelChart] = {}
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(2)
        for wheel, row, column in WHEEL_GRID_LAYOUT:
            chart = MultiChannelChart(self, analysis=analysis)
            chart.set_delta_visible(False)
            chart.set_x_title_visible(False)
            chart.set_channels([family.replace("*", wheel)])
            chart.cursor_moved.connect(self._on_cursor_moved)
            chart.cursor_left.connect(self._on_cursor_left)
            chart.x_range_changed.connect(
                lambda lo, hi, source=chart: self._on_zoomed(source, float(lo), float(hi))
            )
            chart.zoom_reset.connect(lambda source=chart: self._on_zoom_reset(source))
            chart.clicked.connect(self.clicked)
            grid.addWidget(chart, row, column)
            self._charts[wheel] = chart
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

    # ------------------------------------------------------------------
    # What the owner tells the grid (the interface of MultiChannelChart)
    # ------------------------------------------------------------------

    def family(self) -> str:
        return self._family

    def columns(self) -> list[str]:
        """The four columns drawn, front left first."""
        return [self._family.replace("*", wheel) for wheel in self._charts]

    def chart(self, wheel: str) -> MultiChannelChart:
        """The chart of one wheel (``"FL"``, ``"FR"``, ``"RL"``, ``"RR"``)."""
        return self._charts[wheel]

    def set_laps(self, laps: Sequence[LapTelemetry]) -> None:
        for chart in self._charts.values():
            chart.set_laps(laps)

    def set_axis_kind(self, kind: str) -> None:
        for chart in self._charts.values():
            chart.set_axis_kind(kind)

    def set_x_range(self, lo: float, hi: float) -> None:
        for chart in self._charts.values():
            chart.set_x_range(lo, hi)

    def reset_zoom(self) -> None:
        for chart in self._charts.values():
            chart.reset_zoom()

    def x_range(self) -> tuple[float, float] | None:
        return self._first().x_range()

    def x_is_auto(self) -> bool:
        return self._first().x_is_auto()

    def set_bands(self, bands: Sequence[tuple[float, float, str]]) -> None:
        """Shade these stretches of the lap on the four plots (see ``MultiChannelChart``)."""
        for chart in self._charts.values():
            chart.set_bands(bands)

    def set_cursor_x(self, x: float) -> None:
        for chart in self._charts.values():
            chart.set_cursor_x(x)

    def hide_cursor(self) -> None:
        for chart in self._charts.values():
            chart.hide_cursor()

    # ------------------------------------------------------------------

    def _first(self) -> MultiChannelChart:
        return next(iter(self._charts.values()))

    def _on_zoomed(self, source: MultiChannelChart, lo: float, hi: float) -> None:
        """The user zoomed one wheel: the other three follow, then the owner hears."""
        for chart in self._charts.values():
            if chart is not source:
                chart.set_x_range(lo, hi)
        self.x_range_changed.emit(lo, hi)

    def _on_zoom_reset(self, source: MultiChannelChart) -> None:
        for chart in self._charts.values():
            if chart is not source:
                chart.reset_zoom()
        self.zoom_reset.emit()

    def _on_cursor_moved(self, x: float) -> None:
        # The crosshair of the wheel under the pointer is already there.
        self.set_cursor_x(x)
        self.cursor_moved.emit(x)

    def _on_cursor_left(self) -> None:
        # Leaving one wheel for the next is not leaving the grid.
        if any(chart.underMouse() for chart in self._charts.values()):
            return
        self.hide_cursor()
        self.cursor_left.emit()


__all__ = ["WheelGridChart"]
