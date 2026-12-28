"""What the pace and the grip of the last laps draw alike.

They are one picture of two things: the trend at the top, a few round figures
across, a line for each car or tyre and the numbers of the laps at the foot,
with the same laps at the same places. Each window adds the column with what
every line ended at.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from ...i18n import tr
from ...theme import (
    OVERLAY_ABSENT,
    OVERLAY_BAD,
    OVERLAY_BORDER,
    OVERLAY_CAPTION,
    OVERLAY_GOOD,
    OVERLAY_INK,
    OVERLAY_TEXT,
)
from .._format import EMDASH, format_trend
from ..live_data_source import LiveDataSource
from ._base import (
    CENTRE,
    DEFAULT_OPACITY,
    LEFT,
    NOTE_PT,
    PAD,
    RIGHT,
    WRAP,
    _LiveModuleWindow,
    fit_width,
    text_width,
)

# In pixels of the design: the row at the top, the one of the numbers of the
# laps at the foot, and a row of the column.
_HEAD, FOOT = 26.0, 19.0
ROW = 15.0

#: A place of the picture: from its left and from its top, 0 to 1.
Point = tuple[float, float]


class _TrendWindow(_LiveModuleWindow):
    """The last whole laps as lines, with their trend."""

    #: The unit of the trend, and whether it is good news that it rises.
    TREND_UNIT = "s"
    RISE_IS_GOOD = False

    def __init__(
        self, source: LiveDataSource, *, title: str, opacity: float = DEFAULT_OPACITY
    ) -> None:
        super().__init__(source, size=(260, 130), title=title, opacity=opacity)

    def _room(self) -> QRectF:
        """What there is under the row of the trend."""
        px = self._px
        pad = px(PAD)
        return QRectF(pad, px(_HEAD), self.width() - 2.0 * pad, self.height() - px(_HEAD + 5.0))

    def _plot(self, column: float) -> QRectF:
        """Where the lines go, beside a column of that width."""
        px = self._px
        return self._room().adjusted(px(4.0), px(6.0), -column - px(9.0), -px(FOOT))

    def _paint_empty(self, p: QPainter) -> None:
        if not self.is_stale:
            text, font = tr("No whole laps yet"), self._font(NOTE_PT)
            self._draw_text(p, self._room(), CENTRE | WRAP, text, font, OVERLAY_CAPTION)

    def _paint_trend(self, p: QPainter, trend: float | None) -> None:
        px = self._px
        pad = px(PAD)
        row = QRectF(pad, px(5.0), self.width() - 2.0 * pad, px(18.0))
        text, colour = EMDASH, OVERLAY_ABSENT
        if trend is not None:
            text = tr("{change}/lap").format(change=f"{format_trend(trend)} {self.TREND_UNIT}")
            colour = OVERLAY_TEXT
            if trend:
                colour = OVERLAY_GOOD if (trend > 0.0) is self.RISE_IS_GOOD else OVERLAY_BAD
        font = self._font(NOTE_PT + 2.0)
        self._draw_text(p, row, RIGHT, text, font, colour)
        left = row.adjusted(0.0, 0.0, -text_width(font, text) - px(8.0), 0.0)
        name = tr("Trend")
        font = fit_width(self._font(NOTE_PT), name, left.width())
        self._draw_text(p, left, LEFT, name, font, OVERLAY_CAPTION)

    def _paint_marks(
        self, p: QPainter, plot: QRectF, marks: Iterable[tuple[float, str, bool, bool]]
    ) -> None:
        """Some round figures, to tell how much a difference is.

        Each one is how far down its line goes, its text, and whether the text
        goes at the far end and under the line.
        """
        font = self._font(NOTE_PT - 1.5)
        height = self._px(13.0)
        for down, text, far, under in marks:
            y = plot.top() + down * plot.height()
            p.setPen(QPen(OVERLAY_BORDER, max(1.0, self._px(1.0))))
            p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            box = QRectF(plot.left(), y if under else y - height, plot.width(), height)
            self._draw_text(p, box, RIGHT if far else LEFT, text, font, OVERLAY_ABSENT)

    def _pen(self, colour: QColor, width: float) -> QPen:
        line = QPen(colour, self._px(width))
        line.setCapStyle(Qt.PenCapStyle.RoundCap)
        line.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        return line

    def _rim(self) -> float:
        """How much wider than a line the dark one under it is; 0 for none."""
        return 2.4 if self._edged() else 0.0

    def _paint_line(
        self,
        p: QPainter,
        plot: QRectF,
        lines: Sequence[Sequence[Point]],
        colour: QColor,
        width: float,
        *,
        dots: bool,
        rim: float,
    ) -> None:
        """The laps of a car or of a tyre, with a dot at each one or without them."""
        path = QPainterPath()
        for line in lines:
            path.moveTo(_at(plot, line[0]))
            for point in line[1:]:
                path.lineTo(_at(plot, point))
        if rim:
            p.strokePath(path, self._pen(OVERLAY_INK, width + rim))
        p.strokePath(path, self._pen(colour, width))
        # A lap by itself has no line to be seen by.
        points = [_at(plot, point) for line in lines if dots or len(line) == 1 for point in line]
        if rim:
            p.setPen(self._pen(OVERLAY_INK, 2.0 * width + rim))
            p.drawPoints(points)
            p.strokePath(path, self._pen(colour, width))
        p.setPen(self._pen(colour, 2.0 * width))
        p.drawPoints(points)

    def _paint_dot(
        self, p: QPainter, plot: QRectF, point: Point, colour: QColor, width: float
    ) -> None:
        if rim := self._rim():
            p.setPen(self._pen(OVERLAY_INK, width + rim))
            p.drawPoint(_at(plot, point))
        p.setPen(self._pen(colour, width))
        p.drawPoint(_at(plot, point))

    def _paint_laps(self, p: QPainter, plot: QRectF, laps: Iterable[tuple[float, str]]) -> None:
        font, width = self._font(NOTE_PT - 1.0), self._px(30.0)
        for across, text in laps:
            x = plot.left() + across * plot.width()
            box = QRectF(x - width / 2.0, plot.bottom() + self._px(5.0), width, self._px(13.0))
            self._draw_text(p, box, CENTRE, text, font, OVERLAY_ABSENT)


def _at(plot: QRectF, point: Point) -> QPointF:
    across, down = point
    return QPointF(plot.left() + across * plot.width(), plot.top() + down * plot.height())
