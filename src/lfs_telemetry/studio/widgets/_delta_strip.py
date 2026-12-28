"""The time gained or lost against the reference lap, in a strip over the graphs of a page."""

from __future__ import annotations

from PySide6.QtCore import QMargins, QPoint
from PySide6.QtWidgets import QHBoxLayout, QWidget

from ..charts import MultiChannelChart


class DeltaStrip(QWidget):
    """One chart for all the graphs under it, hidden until there is a difference to show."""

    def __init__(self, page: QWidget, *, height: int, axis_kind: str) -> None:
        super().__init__(page)
        self._row = QHBoxLayout(self)
        self.set_insets(0, 0)
        self.chart = MultiChannelChart(self, analysis=True)
        self.chart.set_x_title_visible(False)
        self.chart.set_axis_kind(axis_kind)
        self._row.addWidget(self.chart)
        self.setFixedHeight(height)
        self.hide()

    def set_insets(self, left: int, right: int) -> None:
        """Leave so many pixels free on each side of the chart."""
        margins = QMargins(max(left, 0), 0, max(right, 0), 0)
        if self._row.contentsMargins() != margins:
            self._row.setContentsMargins(margins)

    def line_up_with(self, graph: QWidget) -> None:
        """Make the plot as wide as *graph*, which is on the same page.

        The graphs sit inside a frame, a margin and a scroll bar whose
        widths depend on the style: measured, not assumed, so that one
        crosshair is one straight line from the strip down the page.
        """
        window, origin = self.window(), QPoint(0, 0)
        left = graph.mapTo(window, origin).x() - self.mapTo(window, origin).x()
        self.set_insets(left, self.width() - left - graph.width())
