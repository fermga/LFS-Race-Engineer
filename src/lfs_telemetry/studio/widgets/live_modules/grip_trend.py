"""How the grip goes: what each tyre kept in hand over the last laps, and the mean of the four."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from ....telemetry.tyre_trend import MEAN, TREND_COLOURS, TrendView, TyreLine, grip_trend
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
from ._base import NOTE_PT, PAD, _LiveModuleWindow, fit_width, text_width

_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
_RIGHT = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
_CENTRE = int(Qt.AlignmentFlag.AlignCenter)
_WRAP = int(Qt.TextFlag.TextWordWrap)

# In pixels of the design, as in the picture of the pace: the row at the top,
# the one of the numbers of the laps at the foot, and the column with what
# each tyre kept last, a row to a tyre and one more to their mean.
_HEAD, _FOOT = 26.0, 19.0
_ROW = 15.0
_NAME, _FIGURE = 21.0, 27.0

#: The colour of each line, the mean first.
_COLOURS = {name: QColor(colour) for name, colour in TREND_COLOURS.items()}


class GripTrendWindow(_LiveModuleWindow):
    """The grip each tyre kept in hand over the last ten whole laps: the higher, the more.

    The four tyres are thin lines in the colours they have in Studio, and
    their mean is the line to look at. It is the picture of the pace, with
    the same laps at the same places. Observer draws it for the engineer too.
    """

    MODULE_ID = "grip_trend"

    def __init__(self, source: LiveDataSource, *, opacity: float = 0.85) -> None:
        super().__init__(source, size=(260, 130), title="LFS Live - grip trend", opacity=opacity)

    def _build_view(self) -> TrendView:
        return grip_trend(self._snap)

    def _rooms(self) -> tuple[QRectF, QRectF, QRectF]:
        """Under the row of the trend: all the room, where the lines go and the column of the tyres."""
        px = self._px
        pad = px(PAD)
        room = QRectF(pad, px(_HEAD), self.width() - 2.0 * pad, self.height() - px(_HEAD + 5.0))
        column = px(_NAME + _FIGURE)
        plot = room.adjusted(px(4.0), px(6.0), -column - px(9.0), -px(_FOOT))
        return room, plot, room.adjusted(room.width() - column, 0.0, 0.0, 0.0)

    def _paint_content(self, p: QPainter, view: TrendView) -> None:
        px = self._px
        pad = px(PAD)
        head = QRectF(pad, px(5.0), self.width() - 2.0 * pad, px(18.0))
        self._paint_trend(p, head, view.trend)
        room, plot, column = self._rooms()
        if not view.tyres:
            if not self.is_stale:
                text, font = tr("No whole laps yet"), self._font(NOTE_PT)
                self._draw_text(p, room, _CENTRE | _WRAP, text, font, OVERLAY_CAPTION)
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._paint_marks(p, plot, view)
        self._paint_lines(p, plot, view)
        self._paint_laps(p, plot, view)
        self._paint_tyres(p, column, view)

    def _paint_trend(self, p: QPainter, row: QRectF, trend: float | None) -> None:
        text, colour = EMDASH, OVERLAY_ABSENT
        if trend is not None:
            text = tr("{change}/lap").format(change=f"{format_trend(trend)} %")
            colour = OVERLAY_GOOD if trend > 0.0 else OVERLAY_BAD if trend < 0.0 else OVERLAY_TEXT
        font = self._font(NOTE_PT + 2.0)
        self._draw_text(p, row, _RIGHT, text, font, colour)
        left = row.adjusted(0.0, 0.0, -text_width(font, text) - self._px(8.0), 0.0)
        name = tr("Trend")
        self._draw_text(
            p,
            left,
            _LEFT,
            name,
            fit_width(self._font(NOTE_PT), name, left.width()),
            OVERLAY_CAPTION,
        )

    def _paint_marks(self, p: QPainter, plot: QRectF, view: TrendView) -> None:
        """Some round figures, to tell how much a difference is."""
        font = self._font(NOTE_PT - 1.5)
        height = self._px(13.0)
        for down, value, far, under in view.marks:
            y = plot.top() + down * plot.height()
            p.setPen(QPen(OVERLAY_BORDER, max(1.0, self._px(1.0))))
            p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            self._draw_text(
                p,
                QRectF(plot.left(), y if under else y - height, plot.width(), height),
                _RIGHT if far else _LEFT,
                str(value),
                font,
                OVERLAY_ABSENT,
            )

    def _paint_lines(self, p: QPainter, plot: QRectF, view: TrendView) -> None:
        """A thin line for each tyre, and their mean over them with a dot at each lap."""
        px = self._px

        def at(point: tuple[float, float]) -> QPointF:
            across, down = point
            return QPointF(plot.left() + across * plot.width(), plot.top() + down * plot.height())

        def pen(colour: QColor, width: float) -> QPen:
            line = QPen(colour, px(width))
            line.setCapStyle(Qt.PenCapStyle.RoundCap)
            line.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            return line

        p.setBrush(Qt.BrushStyle.NoBrush)
        edge = 2.4 if self._edged() else 0.0
        # The mean is drawn last, over the tyres.
        for tyre in sorted(view.tyres, key=lambda tyre: tyre.wheel == MEAN):
            main = tyre.wheel == MEAN
            colour, width = _COLOURS[tyre.wheel], 3.2 if main else 1.6
            path = QPainterPath()
            for line in tyre.lines:
                path.moveTo(at(line[0]))
                for point in line[1:]:
                    path.lineTo(at(point))
            if edge and main:
                p.strokePath(path, pen(OVERLAY_INK, width + edge))
            p.strokePath(path, pen(colour, width))
            # A lap by itself has no line to be seen by.
            points = [point for line in tyre.lines if main or len(line) == 1 for point in line]
            if edge and main:
                p.setPen(pen(OVERLAY_INK, 2.0 * width + edge))
                p.drawPoints([at(point) for point in points])
                p.strokePath(path, pen(colour, width))
            p.setPen(pen(colour, 2.0 * width))
            p.drawPoints([at(point) for point in points])

    def _paint_laps(self, p: QPainter, plot: QRectF, view: TrendView) -> None:
        font, width = self._font(NOTE_PT - 1.0), self._px(30.0)
        for across, text in view.laps:
            x = plot.left() + across * plot.width()
            box = QRectF(x - width / 2.0, plot.bottom() + self._px(5.0), width, self._px(13.0))
            self._draw_text(p, box, _CENTRE, text, font, OVERLAY_ABSENT)

    def _paint_tyres(self, p: QPainter, column: QRectF, view: TrendView) -> None:
        """What their mean and each tyre kept over the last lap, each beside its name."""
        row = self._px(_ROW)
        # Beside the lines, not beside the numbers of the laps.
        room = column.adjusted(0.0, 0.0, 0.0, -self._px(_FOOT))
        count = len(view.tyres)
        step = min(row + self._px(4.0), room.height() / count)
        y = room.center().y() - count * step / 2.0
        for tyre in view.tyres:
            self._paint_tyre(p, QRectF(column.left(), y, column.width(), step), tyre)
            y += step

    def _paint_tyre(self, p: QPainter, row: QRectF, tyre: TyreLine) -> None:
        main = tyre.wheel == MEAN
        name = "Ø" if main else tyre.wheel
        figure = f"{tyre.last:.0f}"
        font = self._font(NOTE_PT)
        self._draw_text(p, row, _LEFT, name, font, _COLOURS[tyre.wheel])
        value = row.adjusted(self._px(_NAME), 0.0, 0.0, 0.0)
        font = fit_width(self._font(NOTE_PT + (2.0 if main else 0.0)), figure, value.width())
        self._draw_text(p, value, _RIGHT, figure, font, OVERLAY_TEXT if main else OVERLAY_CAPTION)
