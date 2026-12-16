"""Two plain graphics items the map and elevation docks put in their plots.

Both exist so that the things that change most often cost next to
nothing: the cursor dot is moved, not rebuilt, and the picture of a track
is handed to Qt once and placed with a transform.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPen, QPixmap, QTransform
from PySide6.QtWidgets import QGraphicsEllipseItem, QGraphicsItem, QGraphicsPixmapItem

from ...telemetry.track.overlay import OverlayExtent


class CursorDot(QGraphicsEllipseItem):
    """A dot of fixed size on screen, placed in plot coordinates.

    Moving it is one ``setPos``: nothing is rebuilt and Qt repaints only
    the two small squares it left and entered. Add it to the plot with
    ``ignoreBounds=True`` so that it never changes the range of the view.
    """

    def __init__(self, colour: str, *, size_px: float = 10.0, z: float = 20.0) -> None:
        half = size_px / 2.0
        super().__init__(QRectF(-half, -half, size_px, size_px))
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
        pen = QPen(QColor(colour))
        pen.setWidthF(1.5)
        self.setPen(pen)
        self.setBrush(QBrush(QColor(colour)))
        self.setZValue(z)
        self._colour = colour
        self.hide()

    @property
    def colour(self) -> str:
        return self._colour

    def move_to(self, x: float, y: float) -> None:
        """Show the dot at plot coordinates ``(x, y)``."""
        self.setPos(QPointF(float(x), float(y)))
        if not self.isVisible():
            self.show()

    def position(self) -> tuple[float, float]:
        """Plot coordinates of the dot."""
        pos = self.pos()
        return pos.x(), pos.y()


class TrackPictureItem(QGraphicsPixmapItem):
    """The picture of an environment, laid on the world rectangle it shows.

    The pixmap is kept as Qt decoded it; where it lies, and which way up,
    is a transform. Changing the calibration or the opacity touches
    neither the pixels nor any copy of them.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        # Under every other item of the map (the reference line is at -1).
        self.setZValue(-10)
        self.hide()

    def place(self, extent: OverlayExtent) -> None:
        """Lay the current pixmap on ``extent`` (plot units are metres, +Y up)."""
        pixmap = self.pixmap()
        width_px = max(pixmap.width(), 1)
        height_px = max(pixmap.height(), 1)
        sx = extent.width_m / width_px
        sy = extent.height_m / height_px
        if extent.flip_y:
            # First row of the picture = top (largest Y) of the rectangle.
            transform = QTransform(sx, 0.0, 0.0, -sy, extent.x0_m, extent.y1_m)
        else:
            transform = QTransform(sx, 0.0, 0.0, sy, extent.x0_m, extent.y0_m)
        self.setTransform(transform)

    def show_picture(self, pixmap: QPixmap, extent: OverlayExtent) -> None:
        """Show ``pixmap`` on ``extent``."""
        if self.pixmap().cacheKey() != pixmap.cacheKey():
            self.setPixmap(pixmap)
        self.place(extent)
        self.show()

    def world_rect(self) -> QRectF:
        """The rectangle of the plot the picture covers."""
        return self.mapRectToParent(self.boundingRect())


__all__ = ["CursorDot", "TrackPictureItem"]
