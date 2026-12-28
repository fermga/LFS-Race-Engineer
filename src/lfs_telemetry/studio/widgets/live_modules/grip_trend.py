"""How the grip goes: what each tyre kept in hand over the last laps, and the mean of the four."""

from __future__ import annotations

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QPainter

from ....telemetry.tyre_trend import MEAN, TREND_COLOURS, TrendView, TyreLine, grip_trend
from ...theme import OVERLAY_CAPTION, OVERLAY_TEXT
from ..live_data_source import LiveDataSource
from ._base import DEFAULT_OPACITY, LEFT, NOTE_PT, RIGHT, fit_width
from ._trend import FOOT, ROW, _TrendWindow

# In pixels of the design, the column with what each tyre kept last: a row to
# a tyre and one more to their mean.
_NAME, _FIGURE = 21.0, 27.0

#: The colour of each line, the mean first.
_COLOURS = {name: QColor(colour) for name, colour in TREND_COLOURS.items()}


class GripTrendWindow(_TrendWindow):
    """The grip each tyre kept in hand over the last ten whole laps: the higher, the more.

    The four tyres are thin lines in the colours they have in Studio, and
    their mean is the line to look at. It is the picture of the pace, with
    the same laps at the same places. Observer draws it for the engineer too.
    """

    MODULE_ID = "grip_trend"
    TREND_UNIT = "%"
    RISE_IS_GOOD = True

    def __init__(self, source: LiveDataSource, *, opacity: float = DEFAULT_OPACITY) -> None:
        super().__init__(source, title="LFS Live - grip trend", opacity=opacity)

    def _build_view(self) -> TrendView:
        return grip_trend(self._snap)

    def _paint_content(self, p: QPainter, view: TrendView) -> None:
        self._paint_trend(p, view.trend)
        if not view.tyres:
            self._paint_empty(p)
            return
        room, width = self._room(), self._px(_NAME + _FIGURE)
        plot = self._plot(width)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._paint_marks(p, plot, ((m.down, str(m.value), m.far, m.under) for m in view.marks))
        # The mean is drawn last, over the tyres.
        for tyre in sorted(view.tyres, key=lambda tyre: tyre.wheel == MEAN):
            colour, main = _COLOURS[tyre.wheel], tyre.wheel == MEAN
            thick, rim = (3.2, self._rim()) if main else (1.6, 0.0)
            self._paint_line(p, plot, tyre.lines, colour, thick, dots=main, rim=rim)
        self._paint_laps(p, plot, view.laps)
        self._paint_tyres(p, room.adjusted(room.width() - width, 0.0, 0.0, 0.0), view)

    def _paint_tyres(self, p: QPainter, column: QRectF, view: TrendView) -> None:
        """What their mean and each tyre kept over the last lap, each beside its name."""
        row = self._px(ROW)
        # Beside the lines, not beside the numbers of the laps.
        room = column.adjusted(0.0, 0.0, 0.0, -self._px(FOOT))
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
        self._draw_text(p, row, LEFT, name, font, _COLOURS[tyre.wheel])
        value = row.adjusted(self._px(_NAME), 0.0, 0.0, 0.0)
        font = fit_width(self._font(NOTE_PT + (2.0 if main else 0.0)), figure, value.width())
        self._draw_text(p, value, RIGHT, figure, font, OVERLAY_TEXT if main else OVERLAY_CAPTION)
