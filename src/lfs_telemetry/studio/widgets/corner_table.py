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

A click on a row asks the page to show that corner.
"""

from __future__ import annotations

import math

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from ...telemetry import LapTelemetry
from ...telemetry.corner_report import CornerFigures, corner_table, zone_times, zones
from ...telemetry.corners import Corner, corners_of
from ..i18n import tr, tr_noop
from ..theme import KPI_LEVEL_COLORS, SECONDARY_TEXT_COLOR
from ._format import EMDASH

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
#: What a column holds, for the headers that are too short to say it.
_HEADER_TIPS = {
    4: tr_noop("Where the brake pedal first went on for the corner: metres before its apex."),
    5: tr_noop(
        "Where the throttle was floored again: metres after the apex (negative: before it)."
    ),
    6: tr_noop("Seconds in the corner with a wheel locked, spinning or sliding sideways."),
    8: tr_noop("Time the corner cost (+) or gave (−) against the reference lap."),
}
_PAST_THE_LIMIT = 6
_RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
_LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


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
    sliding = figures.sliding_front_s + figures.sliding_rear_s
    if sliding >= 0.05:
        parts.append(tr("slide {seconds}").format(seconds=f"{sliding:.1f}"))
    return " · ".join(parts) if parts else EMDASH


class CornerTable(QTableWidget):
    """The corners of the lap being read, against the reference lap."""

    #: The user clicked a corner: where it starts, its apex and where it ends (metres).
    corner_chosen = Signal(float, float, float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(0, len(_HEADERS), parent)
        self.setHorizontalHeaderLabels([tr(text) for text in _HEADERS])
        self.verticalHeader().setVisible(False)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        header = self.horizontalHeader()
        # Every column as wide as its title and its figures; the one of
        # words takes what is left.
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(_PAST_THE_LIMIT, QHeaderView.ResizeMode.Stretch)
        header.setMinimumSectionSize(70)
        for column, tip in _HEADER_TIPS.items():
            item = self.horizontalHeaderItem(column)
            if item is not None:
                item.setToolTip(tr(tip))
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.setToolTip(tr("Click a corner to see it on the graphs and on the map."))
        self._corners: list[Corner] = []
        self.cellClicked.connect(self._on_clicked)

    def corners(self) -> list[Corner]:
        """The corners listed, in order."""
        return list(self._corners)

    def cell_text(self, row: int, column: int) -> str:
        item = self.item(row, column)
        return item.text() if item is not None else ""

    def set_laps(self, lap: LapTelemetry | None, reference: LapTelemetry | None) -> None:
        """Fill the table with ``lap``, each figure against ``reference`` when there is one."""
        self._corners = corners_of(lap) if lap is not None else []
        if lap is None or not self._corners:
            self.setRowCount(0)
            self._fit_height()
            return
        laps = [lap] if reference is None else [lap, reference]
        rows = corner_table(laps, self._corners)
        length = lap.axis.track_length_m or max(c.end_m for c in self._corners)
        cut = zones(self._corners, float(length))
        mine = zone_times(lap, cut)
        theirs = zone_times(reference, cut) if reference is not None else None
        lost_in = {zone.corner: index for index, zone in enumerate(cut) if zone.corner is not None}

        self.setRowCount(len(self._corners) + 2)
        for row, (corner, figures) in enumerate(zip(self._corners, rows, strict=True)):
            own = figures[0]
            other = figures[1] if len(figures) > 1 else None
            arrow = "↰" if corner.kind == "left" else "↱"
            self._put(row, 0, f"{corner.number}  {arrow}", _LEFT)
            if own is None:
                for column in range(1, len(_HEADERS)):
                    self._put(row, column, EMDASH)
                continue
            self._put(row, 1, _with_difference(own.entry_kmh, other.entry_kmh if other else None))
            self._put(row, 2, _with_difference(own.min_kmh, other.min_kmh if other else None))
            self._put(row, 3, _with_difference(own.exit_kmh, other.exit_kmh if other else None))
            self._put(row, 4, self._distance(own.brake_from_m, corner.apex_m, before=True))
            self._put(row, 5, self._distance(own.full_throttle_from_m, corner.apex_m, before=False))
            self._put(row, _PAST_THE_LIMIT, _past_the_limit(own), _LEFT)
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
            for column in range(len(_HEADERS)):
                item = self.item(row, column)
                if item is not None:
                    font = item.font()
                    font.setBold(row == base + 1)
                    item.setFont(font)
        self._fit_height()

    # ------------------------------------------------------------------

    @staticmethod
    def _distance(where: float | None, apex_m: float, *, before: bool) -> str:
        if where is None:
            return EMDASH
        metres = round(apex_m - where if before else where - apex_m)
        return str(metres)

    def _put(
        self, row: int, column: int, text: str, align: Qt.AlignmentFlag = _RIGHT
    ) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        item.setTextAlignment(align)
        self.setItem(row, column, item)
        return item

    def _put_delta(self, row: int, lost: float | None) -> None:
        """The last column: time lost (+, red) or gained (−, green) to the reference lap."""
        if lost is None or not math.isfinite(lost):
            item = self._put(row, len(_HEADERS) - 1, EMDASH)
            item.setForeground(QBrush(QColor(SECONDARY_TEXT_COLOR)))
            return
        item = self._put(row, len(_HEADERS) - 1, _signed(lost, 2))
        if lost > LEVEL_S:
            item.setForeground(QBrush(QColor(KPI_LEVEL_COLORS["bad"])))
        elif lost < -LEVEL_S:
            item.setForeground(QBrush(QColor(KPI_LEVEL_COLORS["good"])))

    def _fit_height(self) -> None:
        """As tall as its rows: the page scrolls, not the table."""
        rows = sum(self.rowHeight(row) for row in range(self.rowCount()))
        self.setFixedHeight(self.horizontalHeader().height() + rows + 2 * self.frameWidth() + 2)

    def _on_clicked(self, row: int, _column: int) -> None:
        if 0 <= row < len(self._corners):
            corner = self._corners[row]
            self.corner_chosen.emit(corner.start_m, corner.apex_m, corner.end_m)


__all__ = ["LEVEL_S", "CornerTable"]
