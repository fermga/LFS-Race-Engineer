"""The plain graphics items the map and elevation docks put in their plots.

They exist so that the things that change most often cost next to
nothing: the cursor dot is moved, not rebuilt, and the picture of a track
is handed to Qt once and placed with a transform.

Two kinds of item live on the map:

* those that are part of the track and zoom with it (the picture, the
  outline of the road), in metres;
* those that are read and must keep their size on screen: a number or a
  name beside a point of the track (:class:`MapLabel`), and what sits in a
  corner of the view whatever is shown in it (:class:`MapScaleBar`).

The colour legend has a separate row outside the map.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import numpy as np
from PySide6.QtCore import QLineF, QPointF, QRectF, QSizeF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QPainter,
    QPen,
    QPixmap,
    QTransform,
)
from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsPathItem,
    QGraphicsPixmapItem,
    QWidget,
)

from ...telemetry.track.overlay import OverlayExtent
from ..theme import (
    MAP_EDGE_COLOR,
    MAP_LABEL_BG_COLOR,
    MAP_LABEL_BORDER_COLOR,
    MAP_LABEL_TEXT_COLOR,
    MAP_TARMAC_COLOR,
    PANEL_COLOR,
    TEXT_COLOR,
)
from ._map_road import pit_lane_path, pit_lane_pen, road_path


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


class TrackOutlineItem(QGraphicsPathItem):
    """The road: its two edges as thin lines and the tarmac between them.

    The tarmac is a little lighter than what lies around it, so the track
    reads as a road without the picture and stands out on it.
    """

    def __init__(self) -> None:
        super().__init__()
        pen = QPen(MAP_EDGE_COLOR)
        pen.setWidthF(1.0)
        pen.setCosmetic(True)
        self.setPen(pen)
        self.setBrush(QBrush(MAP_TARMAC_COLOR))
        # A child follows the road layer's visibility and zoom. At the
        # junctions the lap and its edges always draw over the pit guide.
        self.pit_lanes = QGraphicsPathItem(self)
        self.pit_lanes.setFlag(QGraphicsItem.GraphicsItemFlag.ItemStacksBehindParent, True)
        self.pit_lanes.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self.pit_lanes.setPen(pit_lane_pen())
        self.pit_guide = QGraphicsPathItem(self.pit_lanes)
        self.pit_guide.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self.pit_guide.setPen(pit_lane_pen(guide=True))
        # Above the picture, under every line.
        self.setZValue(-5)
        self.hide()

    def set_edges(
        self,
        left_xy: np.ndarray,
        right_xy: np.ndarray,
        *,
        closed: bool,
        pit_paths: Iterable[Iterable[Sequence[float]]] = (),
    ) -> None:
        """Draw the road between two edges, ``(N, 2)`` arrays of map coordinates.

        On a circuit each edge is a ring and the road is what lies between
        the two; on an open path the road is the strip from one edge to
        the other.
        """
        sections = [
            QLineF(lx, ly, rx, ry) for (lx, ly), (rx, ry) in zip(left_xy, right_xy, strict=True)
        ]
        self.setPath(road_path(sections, closed=closed))
        pits = pit_lane_path(pit_paths)
        self.pit_lanes.setPath(pits)
        self.pit_guide.setPath(pits)
        self.pit_lanes.setVisible(not pits.isEmpty())


def _label_font(*, bold: bool = False) -> QFont:
    font = QFont()
    font.setPixelSize(13 if bold else 11)
    font.setBold(bold)
    return font


class MapLabel(QGraphicsItem):
    """A short text on a dark chip, beside a point of the map.

    The chip keeps its size on screen whatever the zoom, and it does not
    sit on its point: it is pushed away from it in a direction given in
    map coordinates. That is how a corner number stays beside the track,
    on the outside of the bend, and never on the line.
    """

    def __init__(self, *, round_chip: bool = False, z: float = 30.0) -> None:
        super().__init__()
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
        self.setZValue(z)
        self._round = round_chip
        self._font = _label_font(bold=round_chip)
        self._text = ""
        self._chip = QRectF()
        self._preferred = QRectF()
        self.hide()

    @property
    def text(self) -> str:
        return self._text

    def place(
        self, text: str, x: float, y: float, away: tuple[float, float], *, gap_px: float = 8.0
    ) -> None:
        """Show ``text`` beside map point ``(x, y)``, ``gap_px`` away along ``away``.

        ``away`` is a direction on the map (east, north); the screen's y
        axis runs the other way.
        """
        metrics = QFontMetricsF(self._font)
        width = metrics.horizontalAdvance(text) + 8.0
        height = metrics.height() + 2.0
        if self._round:
            width = height = max(width, height + 2.0)
        norm = float(np.hypot(away[0], away[1])) or 1.0
        dx, dy = away[0] / norm, -away[1] / norm
        reach = gap_px + abs(dx) * width / 2.0 + abs(dy) * height / 2.0
        self._preferred = QRectF(dx * reach - width / 2.0, dy * reach - height / 2.0, width, height)
        self.set_chip_rect(self._preferred)
        self._text = text
        self.setPos(QPointF(float(x), float(y)))
        self.show()
        self.update()

    def chip_rect(self) -> QRectF:
        """The chip, in pixels from the point the label belongs to."""
        return QRectF(self._chip)

    def preferred_rect(self) -> QRectF:
        """The natural offset before making room for other labels on screen."""
        return QRectF(self._preferred)

    def set_chip_rect(self, chip: QRectF) -> None:
        """Move the chip in screen pixels while keeping its track anchor in metres."""
        if chip != self._chip:
            self.prepareGeometryChange()
            self._chip = QRectF(chip)
            self.update()

    def boundingRect(self) -> QRectF:
        # Include the short leader for a number displaced by a nearby bend.
        bounds = self._chip.united(QRectF(-0.5, -0.5, 1.0, 1.0))
        return bounds.adjusted(-1.0, -1.0, 1.0, 1.0)

    def paint(self, painter: QPainter, _option, _widget=None) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(QPen(MAP_LABEL_BORDER_COLOR, 1.0))
        painter.setBrush(QBrush(MAP_LABEL_BG_COLOR))
        if self._round:
            centre = self._chip.center()
            distance = float(np.hypot(centre.x(), centre.y()))
            if distance > self._chip.width() / 2 + 14:
                # Stop just short of the painted trace and the number itself.
                painter.drawLine(
                    centre * (4.0 / distance),
                    centre * (1.0 - self._chip.width() / (2.0 * distance)),
                )
            painter.drawEllipse(self._chip)
        else:
            painter.drawRoundedRect(self._chip, 3.0, 3.0)
        painter.setFont(self._font)
        painter.setPen(QPen(QColor(MAP_LABEL_TEXT_COLOR)))
        painter.drawText(self._chip, int(Qt.AlignmentFlag.AlignCenter), self._text)


class _CornerPanel(QGraphicsItem):
    """Something drawn on a dark panel in a corner of the view, in pixels.

    Parent it to the view box (not to what the view shows): it then stays
    where it is put and keeps its size while the map is zoomed and moved.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setZValue(100.0)
        self._size = QSizeF()
        self.hide()

    def panel_size(self) -> QSizeF:
        return QSizeF(self._size)

    def _resize(self, width: float, height: float) -> None:
        size = QSizeF(width, height)
        if size != self._size:
            self.prepareGeometryChange()
            self._size = size

    def boundingRect(self) -> QRectF:
        return QRectF(QPointF(0.0, 0.0), self._size)

    def _paint_panel(self, painter: QPainter) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(QPen(MAP_LABEL_BORDER_COLOR, 1.0))
        painter.setBrush(QBrush(MAP_LABEL_BG_COLOR))
        painter.drawRoundedRect(self.boundingRect().adjusted(0.5, 0.5, -0.5, -0.5), 4.0, 4.0)


def same_objects(before: tuple | None, now: tuple) -> bool:
    """Is what is drawn what has to be? The very same objects, or the same text for a name.

    Laps, traces and tables are compared by identity: comparing two laps by
    value would compare all their samples.
    """
    if before is None or len(before) != len(now):
        return False
    return all(a is b or (isinstance(a, str) and a == b) for a, b in zip(before, now, strict=True))


def round_length(at_most_m: float) -> float:
    """The longest of 1, 2 or 5 times a power of ten that is not above ``at_most_m``.

    The length of a scale bar, or the step between the marks of an axis. 0
    when there is no such length (``at_most_m`` is not a positive number).
    """
    if not at_most_m > 0.0 or not np.isfinite(at_most_m):
        return 0.0
    power = 10.0 ** np.floor(np.log10(at_most_m))
    return float(next(m * power for m in (5.0, 2.0, 1.0) if m * power <= at_most_m * (1 + 1e-9)))


class MapScaleBar(_CornerPanel):
    """A bar of a round length (100 m, 200 m, 1 km) with the length written on it.

    It replaces the two axes in metres the map used to have: one glance
    gives the size of what is on screen.
    """

    #: The bar is never longer than this on screen.
    MAX_BAR_PX = 110.0
    _PAD = 7.0

    def __init__(self) -> None:
        super().__init__()
        self._font = _label_font()
        self._length_m = 0.0
        self._bar_px = 0.0
        self._resize(self.MAX_BAR_PX + 2.0 * self._PAD, 30.0)

    @property
    def length_m(self) -> float:
        """Length the bar stands for (0 while nothing is shown)."""
        return self._length_m

    def set_scale(self, metres_per_pixel: float) -> None:
        """Pick the round length that fits for a view of that scale, and show it."""
        length = round_length(self.MAX_BAR_PX * metres_per_pixel)
        if length <= 0.0:
            self.hide()
            return
        self._length_m = length
        self._bar_px = length / metres_per_pixel
        # The panel is as wide as the bar, or as its label when that is longer.
        written = QFontMetricsF(self._font).horizontalAdvance(self.label())
        self._resize(max(self._bar_px, written) + 2.0 * self._PAD, 30.0)
        self.show()
        self.update()

    def label(self) -> str:
        """The length as written on the bar: ``100 m``, ``1 km``."""
        if self._length_m >= 1000.0:
            return f"{self._length_m / 1000.0:g} km"
        return f"{self._length_m:g} m"

    def paint(self, painter: QPainter, _option, _widget=None) -> None:
        self._paint_panel(painter)
        pen = QPen(QColor(TEXT_COLOR), 1.5)
        painter.setPen(pen)
        left = self._PAD
        y = self._size.height() - 8.0
        painter.drawLine(QPointF(left, y), QPointF(left + self._bar_px, y))
        for x in (left, left + self._bar_px):
            painter.drawLine(QPointF(x, y - 4.0), QPointF(x, y))
        painter.setFont(self._font)
        text_box = QRectF(left, 2.0, self._size.width() - 2.0 * left, y - 6.0)
        painter.drawText(
            text_box, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), self.label()
        )


class MapLegend(QWidget):
    """Fixed space below the viewport, including while panning and zooming."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._title = ""
        self._colours: list[QColor] = []
        self._marks: tuple[str, str, str] = ("", "", "")
        self._swatches: list[tuple[QColor, str]] = []
        self.hide()

    def title(self) -> str:
        return self._title

    def marks(self) -> tuple[str, str, str]:
        return self._marks

    def names(self) -> list[str]:
        return [name for _colour, name in self._swatches]

    def show_scale(
        self, title: str, colours: Sequence[QColor], marks: tuple[str, str, str]
    ) -> None:
        self._title, self._colours, self._marks = title, list(colours), marks
        self._swatches = []
        self.setAccessibleName(" · ".join((title, *marks)))
        self.setFixedHeight(self.fontMetrics().height() * 2 + 11)
        self.show()
        self.update()

    def show_swatches(self, title: str, entries: Sequence[tuple[QColor, str]]) -> None:
        self._title, self._swatches = title, list(entries)
        self._colours, self._marks = [], ("", "", "")
        self.setAccessibleName(" · ".join((title, *self.names())))
        self.setFixedHeight(self.fontMetrics().height() * 3 + 6)
        self.show()
        self.update()

    def paintEvent(self, _event) -> None:
        with QPainter(self) as p:
            p.fillRect(self.rect(), QColor(PANEL_COLOR))
            fm = self.fontMetrics()
            h = fm.height()
            width = self.width() - 12
            middle = Qt.AlignmentFlag.AlignVCenter
            p.setPen(QColor(TEXT_COLOR))
            p.drawText(QRectF(6, 2, width, h), middle | Qt.AlignmentFlag.AlignHCenter, self._title)
            if self._colours:
                # The exact palette used on track, including its neutral midpoint.
                for i, colour in enumerate(self._colours):
                    x0 = round(i * width / len(self._colours))
                    x1 = round((i + 1) * width / len(self._colours))
                    p.fillRect(6 + x0, h + 4, x1 - x0, 5, colour)
                row = QRectF(6, h + 9, width, h)
                sides = Qt.AlignmentFlag
                for text, align in zip(
                    self._marks,
                    (sides.AlignLeft, sides.AlignHCenter, sides.AlignRight),
                    strict=True,
                ):
                    p.drawText(row, middle | align, text)
            else:
                for i, (colour, text) in enumerate(self._swatches):
                    x = 6 + (i % 2) * (width // 2)
                    y = 3 + (1 + i // 2) * h
                    p.fillRect(x, y + (h - 8) // 2, 8, 8, colour)
                    box = QRectF(x + 13, y, width // 2 - 14, h)
                    p.drawText(box, middle | Qt.AlignmentFlag.AlignLeft, text)


__all__ = [
    "CursorDot",
    "MapLabel",
    "MapLegend",
    "MapScaleBar",
    "TrackOutlineItem",
    "TrackPictureItem",
    "round_length",
]
