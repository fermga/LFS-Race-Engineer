"""The lap corner by corner, in a table: where the time is.

One row per corner of the track (:mod:`lfs_telemetry.telemetry.corners`)
with what the lap did in it (:mod:`lfs_telemetry.telemetry.corner_report`):
the speed in, the lowest and the speed out, where the brake went on and
where the throttle was floored again, the seconds a tyre was past its
limit, and the time through the corner. With a reference lap every figure
carries its difference to it, and the last column says how much time the
corner cost or gave. Two rows close the table: the stretches between the
corners taken together, and the whole lap, so the column adds up to the
difference between the two laps.

A click, Enter or Space on a row asks the page to show that corner.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QModelIndex, QPersistentModelIndex, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QKeyEvent, QPainter, QResizeEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from ...telemetry import LapTelemetry
from ...telemetry.corner_report import CornerFigures, corner_table, zone_times, zones
from ...telemetry.corners import Corner, corners_of
from .. import theme
from ..i18n import tr, tr_noop
from ..theme import (
    MAP_GAIN_COLOR,
    MAP_LEVEL_COLOR,
    MAP_LOSS_COLOR,
)
from ._format import EMDASH
from ._type import tabular_font

#: A difference of time under this, in seconds, is neither a gain nor a loss.
LEVEL_S = 0.05

_HEADERS = (
    tr_noop("Corner"),
    tr_noop("In [km/h]"),
    tr_noop("Lowest [km/h]"),
    tr_noop("Out [km/h]"),
    tr_noop("Brakes [m before]"),
    tr_noop("Full throttle [m after]"),
    tr_noop("Past the limit [s]"),
    tr_noop("Time [s]"),
    tr_noop("Δ ref [s]"),
)
_PAST_THE_LIMIT = 6
_DELTA = len(_HEADERS) - 1
_RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
_LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


def _bar_help() -> str:
    return tr(
        "Bars compare corners and straights on the same scale. "
        "Left means time gained, right means time lost."
    )


class _DeltaDelegate(QStyledItemDelegate):
    """Draw the signed change beside the value without replacing its selectable text."""

    scale_s = 0.0
    text_width = 0

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> None:
        super().paint(painter, option, index)
        delta = index.data(Qt.ItemDataRole.UserRole)
        if delta is None or self.scale_s == 0 or index.row() == index.model().rowCount() - 1:
            return

        cell = option.rect
        width = cell.width() - self.text_width - 12
        if width >= 44:
            track = QRectF(cell.left() + 6, cell.center().y() - 3, width, 6)
        else:
            # At minimum column width keep every digit and put a thin bar
            # underneath, only if there is enough room below the baseline.
            if cell.height() < option.fontMetrics.height() + 10:
                return
            track = QRectF(cell.left() + 6, cell.bottom() - 3, cell.width() - 12, 3)
        mid = track.center()
        guide = QColor(MAP_LEVEL_COLOR)
        guide.setAlpha(60)
        painter.fillRect(QRectF(track.left(), mid.y(), track.width(), 1), guide)
        # A value shown as ±0.00 has no bar. Keep near-level changes
        # neutral, just like their numbers.
        span = track.width() * 0.5 * round(delta, 2) / self.scale_s
        if span:
            colour = MAP_LEVEL_COLOR
            if abs(delta) > LEVEL_S:
                colour = MAP_LOSS_COLOR if delta > 0 else MAP_GAIN_COLOR
            bar = QRectF(mid.x() + min(0, span), track.top(), abs(span), track.height())
            painter.fillRect(bar, QColor(colour))
        painter.fillRect(
            QRectF(mid.x(), track.top() - track.height() / 2, 1, track.height() * 2),
            QColor(MAP_LEVEL_COLOR),
        )


def _signed(value: float, decimals: int) -> str:
    text = f"{abs(value):.{decimals}f}"
    if float(text) == 0.0:
        return f"±{text}"
    return f"+{text}" if value > 0 else f"−{text}"


def _with_difference(value: float, against: float | None, decimals: int = 0) -> str:
    """``"81 (+4)"``: a figure and, with a reference, its difference to it."""
    if not math.isfinite(value):
        return EMDASH
    text = f"{value:.{decimals}f}"
    if against is None or not math.isfinite(against):
        return text
    return f"{text} ({_signed(value - against, decimals)})"


def _past_the_limit(figures: CornerFigures) -> str:
    """Seconds locked, spinning and sliding (front / rear) in the corner, the ones there are."""
    parts = []
    if figures.locked_s >= 0.05:
        parts.append(tr("lock {seconds}").format(seconds=f"{figures.locked_s:.1f}"))
    if figures.spinning_s >= 0.05:
        parts.append(tr("spin {seconds}").format(seconds=f"{figures.spinning_s:.1f}"))
    # Both axles can slide at the same time. Their durations cannot be added.
    if figures.sliding_front_s >= 0.05:
        parts.append(tr("front slide {seconds}").format(seconds=f"{figures.sliding_front_s:.1f}"))
    if figures.sliding_rear_s >= 0.05:
        parts.append(tr("rear slide {seconds}").format(seconds=f"{figures.sliding_rear_s:.1f}"))
    return " · ".join(parts) if parts else EMDASH


class CornerTable(QTableWidget):
    """The corners of the lap being read, against the reference lap."""

    #: The user clicked a corner: where it starts, its apex and where it ends (metres).
    corner_chosen = Signal(float, float, float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(0, len(_HEADERS), parent)
        self.setFont(tabular_font(self.font(), minimum=9.5))
        self._timing_font = tabular_font(self.font(), minimum=10, weight=QFont.Weight.DemiBold)
        self.setHorizontalHeaderLabels([tr(text) for text in _HEADERS])
        first = self.horizontalHeaderItem(0)
        last = self.horizontalHeaderItem(_DELTA)
        if first is not None and last is not None:
            first.setTextAlignment(_LEFT)
            last.setToolTip(_bar_help())
        self._bars = _DeltaDelegate(self)
        self.setItemDelegateForColumn(_DELTA, self._bars)
        self.verticalHeader().setVisible(False)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        header = self.horizontalHeader()
        header.setHighlightSections(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setMinimumSectionSize(48)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._corners: list[Corner] = []
        theme.on_skin_change(self._apply_skin)
        self.cellClicked.connect(self._on_clicked)
        self.horizontalScrollBar().rangeChanged.connect(self._fit_height)

    def _apply_skin(self) -> None:
        """Only change the brushes. Leave the selected corner and scroll position alone."""
        skin = theme.current_skin()
        for row in range(self.rowCount()):
            link = self.item(row, 0)
            if link is not None and row < len(self._corners):
                link.setForeground(QBrush(QColor(skin.accent)))
            item = self.item(row, _DELTA)
            if item is not None:
                self._style_delta(item)
            if row == self.rowCount() - 1:
                for column in range(self.columnCount()):
                    item = self.item(row, column)
                    if item is not None:
                        item.setBackground(QBrush(QColor(skin.strip)))

    def example(self) -> str:
        """Use the selected corner, or the first until one is selected."""
        if not self._corners:
            return ""
        row = self.currentRow()
        if not 0 <= row < len(self._corners):
            row = 0
        return tr("Corner {n} · Brakes {brake} · Full throttle {throttle}").format(
            n=self._corners[row].number,
            brake=self.cell_text(row, 4),
            throttle=self.cell_text(row, 5),
        )

    @staticmethod
    def explanation() -> str:
        return "\n\n".join(
            (
                tr("The apex is where the bend is tightest. Both laps use the same point."),
                tr("Brakes measures metres before the apex at the first brake input above 2 %."),
                tr(
                    "Full throttle measures metres after the apex when the throttle reaches 98 % from minimum speed onwards. A negative value means before the apex."
                ),
                tr(
                    "Earlier or later in brackets compares your pedal position on the track with the reference lap. A dash means no point was detected. Speeds show the difference in km/h."
                ),
                tr(
                    "Past the limit lists seconds of locking, wheelspin and sliding by axle. The two axles can slide together. Reaching the grip limit alone does not count."
                ),
                tr(
                    "Time is the duration of this section. Δ shows time lost (+) or gained (−) against the reference."
                ),
                _bar_help(),
                tr(
                    "Click a corner or select it and press Enter or Space to see it on the graphs and map."
                ),
            )
        )

    def corners(self) -> list[Corner]:
        """The corners listed, in order."""
        return list(self._corners)

    def cell_text(self, row: int, column: int) -> str:
        item = self.item(row, column)
        return item.text() if item is not None else ""

    def set_laps(
        self,
        lap: LapTelemetry | None,
        reference: LapTelemetry | None,
        *,
        corners: list[Corner] | None = None,
    ) -> None:
        """Measure both laps on the same bands as the graphs and the corner picker."""
        self._bars.scale_s = 0.0
        self._corners = []
        if lap is not None:
            anchor = reference if reference is not None else lap
            self._corners = corners_of(anchor) if corners is None else list(corners)
        if lap is None or not self._corners:
            self.setRowCount(0)
            self._fit_height()
            return
        laps = [lap] if reference is None else [lap, reference]
        rows = corner_table(laps, self._corners)
        length = anchor.axis.track_length_m or max(c.end_m for c in self._corners)
        cut = zones(self._corners, float(length))
        mine = zone_times(lap, cut)
        theirs = zone_times(reference, cut) if reference is not None else None
        lost_in = {zone.corner: index for index, zone in enumerate(cut) if zone.corner is not None}

        self.setRowCount(len(self._corners) + 2)
        for row, (corner, figures) in enumerate(zip(self._corners, rows, strict=True)):
            own = figures[0]
            other = figures[1] if len(figures) > 1 else None
            arrow = "↰" if corner.kind == "left" else "↱"
            link = self._put(row, 0, f"{corner.number}  {arrow}", _LEFT)
            link.setForeground(QBrush(QColor(theme.current_skin().accent)))
            if own is None:
                for column in range(1, len(_HEADERS)):
                    self._put(row, column, EMDASH)
                continue
            self._put(row, 1, _with_difference(own.entry_kmh, other.entry_kmh if other else None))
            self._put(row, 2, _with_difference(own.min_kmh, other.min_kmh if other else None))
            self._put(row, 3, _with_difference(own.exit_kmh, other.exit_kmh if other else None))
            brake = self._distance(
                own.brake_from_m, other.brake_from_m if other else None, corner.apex_m, before=True
            )
            throttle = self._distance(
                own.full_throttle_from_m,
                other.full_throttle_from_m if other else None,
                corner.apex_m,
                before=False,
            )
            self._put(row, 4, brake)
            self._put(row, 5, throttle)
            self._put(row, _PAST_THE_LIMIT, _past_the_limit(own))
            self._put(row, 7, f"{own.time_s:.2f}")
            index = lost_in.get(corner.number)
            lost = None
            if theirs is not None and index is not None:
                lost = float(mine[index] - theirs[index])
            self._put_delta(row, lost)

        # The stretches between the corners, together, and the whole lap.
        straights = [index for index, zone in enumerate(cut) if zone.corner is None]
        base = len(self._corners)
        for row, label, indexes in (
            (base, tr("Straights"), straights),
            (base + 1, tr("Lap"), list(range(len(cut)))),
        ):
            self._put(row, 0, label, _LEFT)
            for column in range(1, 7):
                self._put(row, column, "")
            total = float(sum(mine[i] for i in indexes))
            self._put(row, 7, f"{total:.2f}" if math.isfinite(total) else EMDASH)
            lost = float(sum(mine[i] - theirs[i] for i in indexes)) if theirs is not None else None
            self._put_delta(row, lost)
            if row == base + 1:
                for column in range(len(_HEADERS)):
                    item = self.item(row, column)
                    if item is not None:
                        font = item.font()
                        font.setBold(True)
                        item.setFont(font)
                        item.setBackground(QBrush(QColor(theme.current_skin().strip)))
        self._fit_columns()
        self._fit_height()

    # ------------------------------------------------------------------

    @staticmethod
    def _distance(
        where: float | None, reference: float | None, apex_m: float, *, before: bool
    ) -> str:
        """Display distance from the apex, then compare positions along the track.

        A larger distance *before* the apex means earlier braking. Comparing
        track positions directly keeps earlier/later identical for both pedals,
        including when the two events straddle the apex.
        """
        if where is None or not math.isfinite(where):
            return EMDASH
        metres = round(apex_m - where if before else where - apex_m)
        if reference is None or not math.isfinite(reference):
            return str(metres)
        shift = round(where - reference)
        if shift == 0:
            comparison = tr("same metre")
        elif shift < 0:
            comparison = tr("{n} m earlier").format(n=-shift)
        else:
            comparison = tr("{n} m later").format(n=shift)
        return f"{metres} ({comparison})"

    def _put(
        self, row: int, column: int, text: str, align: Qt.AlignmentFlag = _RIGHT
    ) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        item.setTextAlignment(align)
        if column in (_DELTA - 1, _DELTA):
            item.setFont(self._timing_font)
        self.setItem(row, column, item)
        return item

    @staticmethod
    def _style_delta(item: QTableWidgetItem) -> None:
        skin = theme.current_skin()
        delta = item.data(Qt.ItemDataRole.UserRole)
        if delta is None:
            ink = skin.soft
        elif abs(delta) <= LEVEL_S:
            ink = skin.ink
        else:
            ink = skin.bad if delta > 0 else skin.good
        item.setForeground(QBrush(QColor(ink)))

    def _put_delta(self, row: int, lost: float | None) -> None:
        """The last column: time lost (+, red) or gained (−, green) to the reference lap."""
        if lost is None or not math.isfinite(lost):
            item = self._put(row, _DELTA, EMDASH)
            self._style_delta(item)
            return
        item = self._put(row, _DELTA, _signed(lost, 2))
        item.setData(Qt.ItemDataRole.UserRole, lost)
        # The lap is the sum of the zones, not a zone to scale them against.
        if row < self.rowCount() - 1:
            self._bars.scale_s = max(self._bars.scale_s, abs(round(lost, 2)))
        self._style_delta(item)

    def _fit_columns(self) -> None:
        """Fit all text first, then share spare space between the bars and figures."""
        header = self.horizontalHeader()
        widths = [self.sizeHintForColumn(i) for i in range(self.columnCount())]
        self._bars.text_width = widths[_DELTA]
        widths = [max(header.sectionSizeHint(i), w) for i, w in enumerate(widths)]
        spare = max(0, self.viewport().width() - sum(widths))
        bars = min(10 * self.fontMetrics().height(), spare * 2 // 3) if self._bars.scale_s else 0
        widths[_DELTA] += bars
        share, extra = divmod(spare - bars, _DELTA - 1)
        for i in range(1, _DELTA):
            widths[i] += share + int(i <= extra)
        for i, width in enumerate(widths):
            self.setColumnWidth(i, width)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if event.size().width() != event.oldSize().width():
            self._fit_columns()

    def _fit_height(self) -> None:
        """As tall as its rows: the page scrolls, not the table."""
        rows = sum(self.rowHeight(row) for row in range(self.rowCount()))
        bar = self.horizontalScrollBar()
        extra = bar.sizeHint().height() if bar.maximum() > 0 else 0
        self.setFixedHeight(
            self.horizontalHeader().height() + rows + 2 * self.frameWidth() + extra + 2
        )

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self._on_clicked(self.currentRow(), self.currentColumn())
            event.accept()
            return
        super().keyPressEvent(event)

    def _on_clicked(self, row: int, _column: int) -> None:
        if 0 <= row < len(self._corners):
            corner = self._corners[row]
            self.corner_chosen.emit(corner.start_m, corner.apex_m, corner.end_m)


__all__ = ["LEVEL_S", "CornerTable"]
