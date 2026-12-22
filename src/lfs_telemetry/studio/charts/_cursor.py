"""Move plot cursors without repainting every sample under the old and new positions."""

from __future__ import annotations

import pyqtgraph as pg
from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtGui import QPainter, QTransform
from PySide6.QtWidgets import QGraphicsEffect, QGraphicsItem, QWidget


class _TraceCache(QGraphicsEffect):
    """Let Qt cache the whole group once, regardless of the number of laps.

    The graphics scene invalidates the pixmap when any curve, style or
    transform changes. A zoomed track picture may be far larger than the
    viewport, so fall back to normal clipped painting in that case.
    """

    def draw(self, painter: QPainter) -> None:
        coords = Qt.CoordinateSystem.DeviceCoordinates
        bounds = self.sourceBoundingRect(coords)
        ratio = painter.device().devicePixelRatioF()
        width, height = bounds.width() * ratio, bounds.height() * ratio
        if not (0 < width <= 8192 and 0 < height <= 8192 and width * height <= 1_500_000):
            self.drawSource(painter)
            return
        offset = QPoint()
        pixmap = self.sourcePixmap(coords, offset, QGraphicsEffect.PixmapPadMode.NoPad)
        if pixmap.isNull():
            self.drawSource(painter)
            return
        painter.save()
        painter.setWorldTransform(QTransform())
        painter.drawPixmap(offset, pixmap)
        painter.restore()


class CursorLayer(QObject):
    """A sibling of the plot data, in the same coordinates and clipped by the same view."""

    def __init__(self, plot: pg.PlotWidget, marker: QGraphicsItem) -> None:
        super().__init__(plot)
        view = plot.getViewBox()
        self._markers = pg.ItemGroup(view)
        self._markers.setZValue(view.childGroup.zValue() + 1)
        self._sync(view)
        view.sigTransformChanged.connect(self._sync)
        self.add(marker)
        self._cache: _TraceCache | None = None
        plot.installEventFilter(self)

    def _sync(self, view: pg.ViewBox) -> None:
        self._markers.setTransform(view.childGroup.transform())

    def add(self, marker: QGraphicsItem) -> None:
        marker.setParentItem(self._markers)

    def activate(self) -> None:
        if self._cache is not None:
            return
        plot = self.parent()
        if isinstance(plot, QWidget) and plot.isVisible():
            self._cache = _TraceCache()
            self._markers.parentItem().childGroup.setGraphicsEffect(self._cache)

    def deactivate(self) -> None:
        if self._cache is not None:
            # Removing the effect destroys it and releases its pixmap.
            self._markers.parentItem().childGroup.setGraphicsEffect(None)
            self._cache = None

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Hide:
            self.deactivate()
        return False
