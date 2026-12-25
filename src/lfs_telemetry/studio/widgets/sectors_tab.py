"""Sectors tab — where the time is, sector by sector, across the selected laps.

Mirrors :class:`StintTab` wiring: subscribes to ``laps_selected`` on the
shared :class:`SignalBus` and, when the selection is ready, recomputes
the sector decomposition via :func:`telemetry.sectors.theoretical_best`.

Sector boundaries source (in order of preference):

1. InSim per-lap geometric splits (``insim_split_distances_m``), when
   more than half of the selected laps have the same number of them; the
   boundaries are the median over those laps.
2. Uniform 3-equal sectors (``n_equal=3``): the lap split into thirds.

The view, top to bottom:

* tiles: the best lap, the theoretical best (the sum of the best
  sectors), the time to find (the first minus the second) and the best
  time of each sector with the lap that holds it;
* one line of text: how many sectors and where they come from, and the
  laps that do not count for the best sectors or are not shown, and why;
* the table, which is the main thing: one row per lap, one column per
  sector and one for the lap. Each cell is the time and, beside it, the
  difference to the best of its column. The best of each column is
  marked, the worst lightly; a last row holds the theoretical best. A
  click on a column title sorts by it. Selecting a lap shows its largest
  sector loss and its share of that lap's gap to the theoretical best;
* one chart: the time each lap lost to the best of each sector. Zero is
  the best, so these bars do start at zero, and one scale serves every
  sector. (The chart used to draw the sector times themselves from zero:
  31 to 43 s tall, with the tenths that matter out of sight.)

Nothing about laps and sectors is decided here: the laps are listed and
numbered as the stint has them (:class:`StintTelemetry`: its ``laps`` and
``lap_indices``), cut at the boundaries most of them agree on
(:func:`telemetry.sectors.shared_split_distances_m`), and the sector
times and the best of each sector are those of the project's one
computation of the theoretical best
(:func:`telemetry.sectors.theoretical_best`: only the sectors of flying
laps compete), which is also where the Stint tab takes its figure from.
A lap that is not a flying one is shown with its times, dimmed, drawn
hollow in the chart and named in the text. A lap that does not cover
every sector (a partial lap) is left out and named in the text.
"""

from __future__ import annotations

import contextlib
import logging
import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pyqtgraph as pg
from PySide6.QtCore import QModelIndex, QPersistentModelIndex, QSignalBlocker, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QResizeEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...telemetry import LapTelemetry, StintTelemetry
from ...telemetry.display import axis_range, display_for
from ...telemetry.sectors import shared_split_distances_m, theoretical_best
from .. import theme
from ..chart_theme import style_plot
from ..charts.lap_legend import lap_display_names
from ..i18n import tr
from ..models import LapLoader
from ..models.lap_set import LapSet
from ..signals import SignalBus
from ..theme import trace_color
from ._chart_export import add_table_exports
from ._format import format_finite, format_lap_time_s, format_signed_delta_s
from ._info_button import InfoButton
from ._session_help import session_help
from ._tiles import TileRow
from ._type import installed_family, tabular_font
from .stint_tab import selection_status_html, swatch_html, with_failures

LOG = logging.getLogger(__name__)

# Sectors used when the laps carry no InSim splits.
_UNIFORM_SECTORS = 3
# The quantity the chart draws: its unit and the rule of its axis are in
# ``telemetry.display``.
_LOST = "sector_time_lost_s"
# Up to this many bars each one has its value written on it; beyond, the
# texts would run into each other and the table has every number anyway.
_MAX_BAR_LABELS = 12
# Up to this many laps every lap has its tick under the chart.
_MAX_LAP_TICKS = 24
# The chart is laid out for at least this many laps: the bars of two laps
# are not drawn half a window wide.
_MIN_LAP_SLOTS = 3
# The chart is not stretched beyond this: with three laps the table is
# short, and nine bars need no more room to be read.
_CHART_MAX_HEIGHT = 440
# How much of its colour the bar of a lap that does not count is filled with (0..255).
_GHOST_ALPHA = 40
# How opaque the ground of a text written over a bar is (0..255).
_LABEL_GROUND_ALPHA = 215
# A time column is at least this wide, whatever its font says.
_TIME_COLUMN_MIN_WIDTH = 94

# What a cell of the table holds besides its text.
_ROLE_SORT = int(Qt.ItemDataRole.UserRole)
_ROLE_TIME = _ROLE_SORT + 1
_ROLE_DELTA = _ROLE_SORT + 2
_ROLE_MARK = _ROLE_SORT + 3
_ROLE_LAP_ROW = _ROLE_SORT + 4
# Marks of a cell: the best of its column, the worst, a lap that does not
# count, the row of the theoretical best.
_BEST, _WORST, _OFF, _TOTAL = "best", "worst", "off", "total"


def _sector_color(index: int) -> str:
    colors = (
        ("#095d9e", "#904d00", "#35731a", "#b02a39", "#76409b", "#736000")
        if theme.current_skin().light
        else theme.SECTOR_COLORS
    )
    return colors[index % len(colors)]


def _fmt_s(v: float) -> str:
    return format_finite(v, digits=3)


@dataclass(frozen=True)
class SectorTable:
    """Sector times of the laps that cover every sector.

    Attributes
    ----------
    numbers:
        The number each row's lap is shown with (``StintTelemetry.lap_indices``).
    names:
        The name of each row's lap, as the rest of Studio names it.
    trace_indices:
        Position in the selection, so each row uses the same colour as in Telemetry.
    times:
        Seconds, one row per lap and one column per sector.
    competing:
        One flag per row: whether the sectors of that lap compete for
        the best (only those of a flying lap do).
    best:
        Fastest time of each sector over the rows that compete; NaN when
        none does.
    best_rows:
        The row that holds the best of each sector; ``-1`` when no row does.
    from_insim:
        True when the boundaries are the InSim splits, False for equal
        sectors.
    skipped:
        Numbers of the selected laps that are not in the table: no
        usable distance or time, or not every sector covered.
    laps:
        The laps in chart order, excluding skipped laps, for export.
    """

    numbers: list[int]
    names: list[str]
    trace_indices: list[int]
    times: np.ndarray
    competing: list[bool]
    best: np.ndarray
    best_rows: list[int]
    from_insim: bool
    skipped: list[int]
    laps: Sequence[LapTelemetry] = ()

    @property
    def colours(self) -> list[str]:
        """Resolve the original selection colours in the current skin."""
        return [trace_color(index) for index in self.trace_indices]

    @property
    def theoretical_best_s(self) -> float:
        """Sum of the best sectors; NaN while a sector has no best."""
        if not np.isfinite(self.best).all():
            return float("nan")
        return float(self.best.sum())

    @property
    def not_competing(self) -> list[int]:
        """Numbers of the laps in the table whose sectors set no best."""
        return [
            number
            for number, competes in zip(self.numbers, self.competing, strict=True)
            if not competes
        ]

    @property
    def lap_times_s(self) -> np.ndarray:
        """The time of each row's lap: the sum of its sectors."""
        return np.asarray(self.times.sum(axis=1), dtype=float)

    @property
    def best_lap_row(self) -> int:
        """The row of the quickest lap among those that compete; ``-1`` when none does."""
        laps = np.where(self.competing, self.lap_times_s, np.nan)
        return int(np.nanargmin(laps)) if np.isfinite(laps).any() else -1

    @property
    def lost_s(self) -> np.ndarray:
        """What each row lost to the best of each sector (NaN where there is no best).

        Never negative for a lap that competes. A lap that does not can
        have been quicker than the best: its sectors do not set it.
        """
        return np.asarray(self.times - self.best[None, :], dtype=float)


def stint_view(laps: Sequence[LapTelemetry]) -> tuple[list[LapTelemetry], list[int]]:
    """``laps`` in the order of the stint, and the number each is shown with.

    As the Stint tab lists and numbers them. If no stint can be built
    from them, they stay as given and are numbered from 1.
    """
    try:
        stint = StintTelemetry.from_laps(laps)
        return list(stint.laps), list(stint.lap_indices)
    except Exception:
        LOG.warning("the laps could not be put in stint order", exc_info=True)
        return list(laps), list(range(1, len(laps) + 1))


def sector_table(laps: Sequence[LapTelemetry]) -> SectorTable | None:
    """Split ``laps`` into sectors, in stint order; ``None`` when none can be split.

    ``laps`` come in the order of the selection: that is the order the
    laps take their colours from, here as in the Telemetry tab.
    """
    names = lap_display_names(laps)
    position = {id(lap): index for index, lap in enumerate(laps)}
    laps, numbers = stint_view(laps)
    boundaries = shared_split_distances_m(laps)
    try:
        result = theoretical_best(laps, boundaries_m=boundaries, n_equal=_UNIFORM_SECTORS)
    except Exception:
        LOG.warning("the laps could not be split into sectors", exc_info=True)
        result = None
    if result is None:
        return None
    # A lap whose file does not hold every sector has no row.
    whole = np.isfinite(result.sector_times_s).all(axis=1)
    if not whole.any():
        return None
    places = [position.get(id(lap), index) for index, lap in enumerate(laps)]
    row_of = {int(index): row for row, index in enumerate(np.flatnonzero(whole))}
    return SectorTable(
        numbers=[number for number, kept in zip(numbers, whole, strict=True) if kept],
        names=[names[place] for place, kept in zip(places, whole, strict=True) if kept],
        trace_indices=[place for place, kept in zip(places, whole, strict=True) if kept],
        times=result.sector_times_s[whole],
        competing=[bool(flag) for flag in result.took_part[whole]],
        best=result.best_sector_s.copy(),
        best_rows=[row_of.get(int(index), -1) for index in result.best_sector_lap],
        from_insim=bool(boundaries),
        skipped=[number for number, kept in zip(numbers, whole, strict=True) if not kept],
        laps=[lap for lap, kept in zip(laps, whole, strict=True) if kept],
    )


def sectors_notes_html(table: SectorTable) -> str:
    """The line of text under the tiles: the sectors, and the laps left out and why."""
    n_laps, n_sectors = table.times.shape
    source = tr("InSim splits") if table.from_insim else tr("equal distances")
    parts = [tr("{secs} sectors ({src})").format(secs=n_sectors, src=source)]
    if table.not_competing:
        parts.append(
            tr("Not counted for the best sectors (not flying laps): {laps}").format(
                laps=", ".join(f"L{number}" for number in table.not_competing)
            )
        )
    if table.skipped:
        parts.append(
            tr("Not shown (no complete set of sector times): {laps}").format(
                laps=", ".join(f"L{number}" for number in table.skipped)
            )
        )
    if n_laps < 2:
        parts.append(tr("Select two or more laps to see where each one loses time."))
    return "  ·  ".join(parts)


def sector_tiles(table: SectorTable) -> dict[str, tuple[str, str]]:
    """``{key: (value, note)}`` of the tiles: best lap, theoretical best, time to find, sectors.

    The keys are ``best``, ``theoretical``, ``to_find`` and ``s1``,
    ``s2``... A figure that cannot be given (no flying lap in the table)
    has an empty value.
    """
    tiles: dict[str, tuple[str, str]] = {}
    row = table.best_lap_row
    best_lap = float(table.lap_times_s[row]) if row >= 0 else float("nan")
    tiles["best"] = (
        format_lap_time_s(best_lap, fallback=""),
        f"L{table.numbers[row]}" if row >= 0 else "",
    )
    theoretical = table.theoretical_best_s
    known = math.isfinite(theoretical)
    tiles["theoretical"] = (
        format_lap_time_s(theoretical, fallback=""),
        tr("sum of the best sectors") if known else "",
    )
    to_find = best_lap - theoretical
    tiles["to_find"] = (
        f"{_fmt_s(max(to_find, 0.0))} s" if known else "",
        tr("best sum − theoretical") if known else "",
    )
    for index, (seconds, holder) in enumerate(zip(table.best, table.best_rows, strict=True)):
        tiles[f"s{index + 1}"] = (
            format_finite(float(seconds), digits=3, suffix=" s", fallback=""),
            f"L{table.numbers[holder]}" if holder >= 0 else "",
        )
    return tiles


def _sector_loss_html(table: SectorTable, row: int) -> str:
    """Compare one flying lap with the best sectors, not the best complete lap."""
    lap = swatch_html(table.colours[row], f"L{table.numbers[row]}") + " &nbsp;·&nbsp; "
    if not table.competing[row]:
        return lap + tr("Not a flying lap. Excluded from the comparison.")
    if sum(table.competing) < 2:
        return lap + tr("Two flying laps are needed for comparison.")
    losses = np.maximum(table.times[row] - table.best, 0.0)
    sector = int(np.argmax(losses))
    seconds = float(losses[sector])
    if round(seconds, 3) == 0:
        return lap + tr("Matches the best in every sector.")
    share = tr("{share} % of the total time lost on this lap").format(
        share=round(100 * seconds / float(losses.sum()))
    )
    colour = _sector_color(sector)
    return (
        lap
        + tr("Largest sector loss")
        + " &nbsp;"
        + swatch_html(colour)
        + f"<b style='color:{theme.current_skin().bad}'>S{sector + 1} {format_signed_delta_s(seconds)} s</b>"
        f" &nbsp;·&nbsp; {share}"
    )


# ---------------------------------------------------------------------------
# The table
# ---------------------------------------------------------------------------


class _Cell(QTableWidgetItem):
    """A cell that sorts by a number, and stays last when it is of the pinned row."""

    def __init__(self, text: str, key: float, *, pinned: bool = False) -> None:
        super().__init__(text)
        self._pinned = pinned
        self.setData(_ROLE_SORT, float(key))
        self.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)

    def __lt__(self, other: QTableWidgetItem) -> bool:
        pinned = isinstance(other, _Cell) and other._pinned
        if self._pinned != pinned:
            # The theoretical best is the last row whichever way the column is sorted.
            table = self.tableWidget()
            descending = (
                table is not None
                and table.horizontalHeader().sortIndicatorOrder() == Qt.SortOrder.DescendingOrder
            )
            return self._pinned if descending else pinned
        return float(self.data(_ROLE_SORT)) < float(other.data(_ROLE_SORT))


class _SectorGrid(QTableWidget):
    """Keep the numeric columns readable and share spare space with the lap names."""

    _widths: tuple[int, ...] = ()

    def fit_columns(self) -> None:
        self._widths = tuple(
            max(self.sizeHintForColumn(col), self.horizontalHeader().sectionSizeHint(col))
            for col in range(1, self.columnCount())
        )
        self._distribute()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._distribute()

    def _distribute(self) -> None:
        widths = self._widths
        if not widths or not self.rowCount() or len(widths) + 1 != self.columnCount():
            return
        available = self.viewport().width()
        name = max(116, min(available // 3, available - sum(widths)))
        self.setColumnWidth(0, name)
        spare = max(0, available - name - sum(widths))
        extra, remainder = divmod(spare, len(widths))
        for col, width in enumerate(widths, 1):
            self.setColumnWidth(col, width + extra + int(col <= remainder))
        # Leave room for a scroll bar only if the columns actually need one.
        bar = (
            self.horizontalScrollBar().sizeHint().height() if name + sum(widths) > available else 0
        )
        top = self.horizontalHeader().sizeHint().height() + 2 * self.frameWidth()
        needed = top + self.verticalHeader().length() + bar
        self.setMaximumHeight(needed)
        self.setMinimumHeight(min(needed, top + 4 * self.rowHeight(0)))


def _digits_font(font: QFont, *, bold: bool = False) -> QFont:
    """Align the clocks even as the fastest lap switches to bold."""
    weight = QFont.Weight.Bold if bold else QFont.Weight.Medium
    out = tabular_font(font, minimum=10.5, weight=weight)
    out.setFamily(installed_family(theme.current_skin().digits))
    return out


def _difference_font(font: QFont) -> QFont:
    return tabular_font(font, minimum=9, weight=QFont.Weight.DemiBold)


class _TimeCellDelegate(QStyledItemDelegate):
    """Draws a time and, beside it, its difference to the best of the column."""

    _PAD = 5
    _GAP = 6

    def _delta_width(self, font: QFont, delta: str) -> int:
        metrics = QFontMetrics(_difference_font(font))
        return max(metrics.horizontalAdvance(t) for t in ("+00.000", tr("best"), delta)) + 2

    def sizeHint(
        self, option: QStyleOptionViewItem, index: QModelIndex | QPersistentModelIndex
    ) -> QSize:
        size = super().sizeHint(option, index)
        time = str(index.data(_ROLE_TIME) or "")
        if not time:
            return size
        font = option.font
        width = QFontMetrics(_digits_font(font, bold=True)).horizontalAdvance(time)
        delta = str(index.data(_ROLE_DELTA) or "")
        width += self._GAP + self._delta_width(font, delta) + 2 * self._PAD
        return QSize(max(width, _TIME_COLUMN_MIN_WIDTH), max(size.height(), 32))

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> None:
        # The face of the cell, as the style draws it: these cells have no text of their own.
        super().paint(painter, option, index)
        time = str(index.data(_ROLE_TIME) or "")
        if not time:
            return
        delta = str(index.data(_ROLE_DELTA) or "")
        mark = str(index.data(_ROLE_MARK) or "")
        rect = option.rect
        font = option.font
        painter.save()
        skin = theme.current_skin()
        colour = QColor(skin.soft if mark == _OFF else skin.good if mark == _BEST else skin.ink)
        if mark in (_BEST, _WORST):
            accent = QColor(skin.good if mark == _BEST else skin.bad)
            # Avoid stacking two tints under coloured numbers in the selected row.
            if not option.state & QStyle.StateFlag.State_Selected:
                wash = QColor(accent)
                wash.setAlpha(14)
                painter.fillRect(rect, wash)
            if mark == _BEST:
                painter.fillRect(rect.left() + 2, rect.top() + 5, 3, rect.height() - 10, accent)
        delta_width = self._delta_width(font, delta)
        flags = Qt.AlignmentFlag.AlignRight.value | Qt.AlignmentFlag.AlignVCenter.value
        # From the right: the difference, then the time, each to its own edge.
        digits = QFontMetrics(_digits_font(font, bold=True))
        sample = "8:88.888" if index.column() == index.model().columnCount() - 1 else "88.888"
        inset = max(
            self._PAD,
            (rect.width() - digits.horizontalAdvance(sample) - delta_width - self._GAP) // 2,
        )
        time_rect = rect.adjusted(self._PAD, 0, -(inset + delta_width + self._GAP), 0)
        delta_rect = rect.adjusted(rect.width() - inset - delta_width, 0, -inset, 0)
        painter.setFont(_digits_font(font, bold=mark in (_BEST, _TOTAL)))
        painter.setPen(colour)
        painter.drawText(time_rect, flags, time)
        painter.setFont(_difference_font(font))
        painter.setPen(
            QColor(
                theme.current_skin().good
                if mark == _BEST
                else theme.current_skin().bad
                if mark == _WORST
                else theme.current_skin().soft
            )
        )
        painter.drawText(delta_rect, flags, tr("best") if mark == _BEST else delta)
        painter.restore()


def _time_cell(time: str, delta: str, mark: str, key: float, *, pinned: bool = False) -> _Cell:
    """A cell the delegate draws; its plain text (time and difference) is for reading aloud."""
    cell = _Cell("", key, pinned=pinned)
    cell.setData(_ROLE_TIME, time)
    cell.setData(_ROLE_DELTA, delta)
    cell.setData(_ROLE_MARK, mark)
    description = tr("best") if mark == _BEST else delta
    cell.setData(Qt.ItemDataRole.AccessibleTextRole, f"{time} {description}".strip())
    if pinned:
        cell.setBackground(QColor(theme.current_skin().tile))
    return cell


def _marks(column: np.ndarray, competing: Sequence[bool]) -> list[str]:
    """Best, worst, "does not count" or nothing for each lap of one column of times.

    Laps that tie for the best are all the best. The worst is marked
    from three laps on: with two there is a best and the other one.
    """
    marks = ["" if competes else _OFF for competes in competing]
    counted = [row for row, competes in enumerate(competing) if competes]
    if not counted:
        return marks
    # A relative tolerance grows with the lap length and used to mark
    # a full millisecond as a tie. Match the displayed precision instead.
    values = np.round(column[counted], 3)
    quickest, slowest = float(values.min()), float(values.max())
    for row, value in zip(counted, values, strict=True):
        if value == quickest:
            marks[row] = _BEST
        elif len(counted) >= 3 and value == slowest:
            marks[row] = _WORST
    return marks


class SectorsTab(QWidget):
    """Tiles, the table of sector times and the chart of time lost per sector."""

    def __init__(
        self,
        loader: LapLoader,
        signals: SignalBus,
        parent: QWidget | None = None,
        *,
        selection: LapSet | None = None,
    ) -> None:
        super().__init__(parent)
        self._signals = signals
        self._selection = selection or LapSet(loader, signals, self, compare=False)
        self._loaded = self._selection.loaded
        self._failed = self._selection.failed

        self._tiles = TileRow(self)
        self._tiles.add_tile("best", tr("Best sector sum"))
        self._tiles.add_tile("theoretical", tr("Theoretical best"))
        self._tiles.add_tile("to_find", tr("Time to find"))
        # One tile per sector, added when a selection has that many.
        self._sector_tiles = 0

        self._summary = QLabel(tr("No laps selected."), self)
        self._summary.setWordWrap(True)
        theme.set_style(self._summary, "color:@soft; padding:2px 2px;")
        self._summary.setTextFormat(Qt.TextFormat.RichText)

        self._table_heading = QWidget(self)
        heading = QHBoxLayout(self._table_heading)
        heading.setContentsMargins(2, 0, 0, 0)
        title = QLabel(tr("Sector times"))
        theme.set_style(title, "color:@ink; font-size:10pt; font-weight:600;")
        heading.addWidget(title)
        heading.addWidget(InfoButton(title.text(), session_help(title.text())))
        self._table = _SectorGrid(self)
        # Keep the best / worst colours legible when the row is highlighted.
        theme.set_style(
            self._table, "QTableWidget {selection-background-color:@strip; selection-color:@ink;}"
        )
        self._table.setItemDelegate(_TimeCellDelegate(self._table))
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.currentCellChanged.connect(self._on_lap_row_changed)
        self._table.setAlternatingRowColors(True)
        # A file name too long for its column loses its middle, not its end
        # (where the lap number is), and stays on one line.
        self._table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self._table.setWordWrap(False)
        self._table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self._table.verticalHeader().hide()
        self._table.horizontalHeader().setHighlightSections(False)
        self._table.horizontalHeader().setSortIndicatorShown(True)

        self._sectors: SectorTable | None = None
        self._picked_lap: Path | None = None
        self._loss = QLabel(self)
        self._loss.setTextFormat(Qt.TextFormat.RichText)
        self._loss.setWordWrap(True)
        self._loss.setToolTip(tr("Select a lap in the table."))
        theme.set_style(
            self._loss, "background:@tile; color:@ink; padding:4px 8px; border-radius:4px;"
        )

        self._chart_title = QLabel(
            tr("Time lost to the best of each sector ({unit})").format(
                unit=display_for(_LOST).unit
            ),
            self,
        )
        theme.set_style(
            self._chart_title, "color:@ink; font-size:10pt; font-weight:600; padding-left:2px;"
        )
        self._chart_title.setWordWrap(True)
        self._legend = QLabel("", self)
        self._legend.setTextFormat(Qt.TextFormat.RichText)
        theme.set_style(self._legend, "color:@ink; padding-left:2px;")
        self._legend.setWordWrap(True)

        self._plot_widget = pg.PlotWidget(self)
        style_plot(self._plot_widget)
        self._plot: pg.PlotItem = self._plot_widget.getPlotItem()
        self._plot.setMenuEnabled(False)
        self._plot.hideButtons()
        self._plot.setMouseEnabled(x=False, y=False)
        self._plot.showGrid(x=False, y=True, alpha=0.12)
        for name in ("left", "bottom"):
            axis = self._plot.getAxis(name)
            axis.setStyle(maxTickLevel=0)
            # Neither seconds nor lap positions are a quantity to rescale ("x0.001").
            axis.enableAutoSIPrefix(False)
        self._plot_widget.setMinimumHeight(200)
        self._dyn_items: list[pg.GraphicsObject] = []

        # The chart with its title and legend: shown and hidden as one.
        self._chart_box = QWidget(self)
        chart_layout = QVBoxLayout(self._chart_box)
        chart_layout.setContentsMargins(0, 4, 0, 0)
        chart_layout.setSpacing(2)
        caption = QHBoxLayout()
        caption.setSpacing(6)
        caption.addWidget(self._chart_title, 1)
        caption.addWidget(
            InfoButton(self._chart_title.text(), session_help(self._chart_title.text()))
        )
        self._chart_laps: Sequence[LapTelemetry] = ()
        self._chart_columns: dict[str, object] = {}
        add_table_exports(
            caption,
            self._chart_title.text(),
            self._plot_widget,
            lambda: pd.DataFrame(self._chart_columns, copy=False),
            lambda: self._chart_laps,
            legend=self._legend,
        )
        chart_layout.addLayout(caption)
        # Outside the plot, on a line of its own: it wraps in a narrow tab
        # instead of running out of it.
        chart_layout.addWidget(self._legend)
        chart_layout.addWidget(self._plot_widget, 1)
        self._chart_box.setMaximumHeight(_CHART_MAX_HEIGHT)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)
        layout.addWidget(self._tiles)
        details = QHBoxLayout()
        details.addWidget(self._table_heading)
        details.addWidget(self._summary, 1)
        layout.addLayout(details)
        layout.addWidget(self._table, 3)
        layout.addWidget(self._loss)
        layout.addWidget(self._chart_box, 2)
        # Takes the room of the table and the chart while they are hidden.
        layout.addStretch(0)
        self._show_nothing(tr("No laps selected."))

        self._selection.changed.connect(self._refresh)
        theme.on_skin_change(self._apply_skin)

    def _apply_skin(self) -> None:
        style_plot(self._plot_widget)
        table = self._sectors
        if table is None:
            return
        # The table may be sorted. Keep both that order and the manual selection.
        widget = self._table
        colors = table.colours
        for position in range(widget.rowCount()):
            name = widget.item(position, 0)
            if name is None:
                continue
            row = name.data(_ROLE_LAP_ROW)
            if row is None:
                for column in range(widget.columnCount()):
                    cell = widget.item(position, column)
                    if cell is not None:
                        cell.setBackground(QColor(theme.current_skin().tile))
            else:
                name.setData(Qt.ItemDataRole.DecorationRole, QColor(colors[row]))
                if not table.competing[row]:
                    name.setForeground(QColor(theme.current_skin().soft))
                if position == widget.currentRow():
                    self._loss.setText(_sector_loss_html(table, row))
        self._draw(table)

    def _on_lap_row_changed(self) -> None:
        """Track the original row across sorting and the chosen file across loads."""
        table = self._sectors
        if table is None:
            return
        name = self._table.item(self._table.currentRow(), 0)
        row = name.data(_ROLE_LAP_ROW) if name is not None else None
        if row is None:  # The theoretical best is not an actual lap.
            self._loss.setText(tr("Select a lap in the table."))
            return
        self._picked_lap = table.laps[row].source_path
        self._loss.setText(_sector_loss_html(table, row))

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def _clear_plot(self) -> None:
        for it in self._dyn_items:
            with contextlib.suppress(Exception):
                self._plot.removeItem(it)
        self._dyn_items.clear()
        self._chart_laps = ()
        self._chart_columns.clear()
        self._plot.getAxis("bottom").setTicks(None)

    def _show_nothing(self, text: str) -> None:
        """No sector times to show: ``text`` says why, and nothing of a previous selection stays."""
        self._summary.setText(text)
        self._tiles.clear_values()
        self._sectors = None
        self._loss.clear()
        self._loss.hide()
        self._table.setSortingEnabled(False)
        self._table.setRowCount(0)
        self._table_heading.hide()
        self._table.hide()
        self._clear_plot()
        self._chart_box.hide()

    def _refresh(self, ordered: list[LapTelemetry]) -> None:
        if self._picked_lap not in self._selection.paths:
            self._picked_lap = None
        if not ordered:
            text = (
                selection_status_html(self._selection.paths, self._loaded, self._failed)
                if self._selection.paths
                else tr("No laps selected.")
            )
            self._show_nothing(text)
            return
        table = sector_table(ordered)
        if table is None:
            self._show_nothing(
                with_failures(
                    tr("Sectors unavailable (no usable distance/time data)."), self._failed
                )
            )
            return
        self._summary.setText(with_failures(sectors_notes_html(table), self._failed))
        self._table_heading.show()
        self._fill_tiles(table)
        self._sectors = table
        # A default row picked during loading must not override a manual choice.
        with QSignalBlocker(self._table):
            self._fill_table(table)
        self._draw(table)

    def _fill_tiles(self, table: SectorTable) -> None:
        tiles = sector_tiles(table)
        n_sectors = table.times.shape[1]
        while self._sector_tiles < n_sectors:
            self._sector_tiles += 1
            self._tiles.add_tile(
                f"s{self._sector_tiles}", tr("Best S{n}").format(n=self._sector_tiles)
            )
        for number in range(1, self._sector_tiles + 1):
            self._tiles.tile(f"s{number}").setVisible(number <= n_sectors)
        for key, (value, note) in tiles.items():
            self._tiles.tile(key).set_value(value, note)

    def _fill_table(self, table: SectorTable) -> None:
        """One row per lap and the theoretical best last; sorted by lap until a title is clicked."""
        n_laps, n_sectors = table.times.shape
        widget = self._table
        widget.setSortingEnabled(False)
        widget.clear()
        widget.setRowCount(n_laps + 1)
        widget.setColumnCount(n_sectors + 2)
        widget.setHorizontalHeaderLabels(
            [tr("Lap"), *(f"S{index + 1} (s)" for index in range(n_sectors)), tr("Sector sum")]
        )
        lap_header = widget.horizontalHeaderItem(0)
        if lap_header is not None:
            lap_header.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        lap_times = table.lap_times_s
        best_row = table.best_lap_row
        best_lap = float(lap_times[best_row]) if best_row >= 0 else float("nan")
        marks = [_marks(table.times[:, k], table.competing) for k in range(n_sectors)]
        lap_marks = _marks(lap_times, table.competing)
        flying = [row for row, counts in enumerate(table.competing) if counts]
        selected = flying[1] if len(flying) > 1 else flying[0] if flying else 0
        names = []
        colors = table.colours
        for row in range(n_laps):
            name = _Cell(f"L{table.numbers[row]} · {table.names[row]}", float(table.numbers[row]))
            name.setToolTip(name.text())
            names.append(name)
            name.setData(_ROLE_LAP_ROW, row)
            if self._picked_lap is not None and table.laps[row].source_path == self._picked_lap:
                selected = row
            name.setData(Qt.ItemDataRole.DecorationRole, QColor(colors[row]))
            if not table.competing[row]:
                name.setForeground(QColor(theme.current_skin().soft))
                name.setData(
                    Qt.ItemDataRole.AccessibleDescriptionRole,
                    tr("{name}: not a flying lap, its sectors do not count for the best").format(
                        name=table.names[row]
                    ),
                )
            widget.setItem(row, 0, name)
            for k in range(n_sectors):
                seconds = float(table.times[row, k])
                widget.setItem(
                    row,
                    k + 1,
                    _time_cell(
                        _fmt_s(seconds),
                        _delta_text(seconds - float(table.best[k]), marks[k][row]),
                        marks[k][row],
                        seconds,
                    ),
                )
            total = float(lap_times[row])
            widget.setItem(
                row,
                n_sectors + 1,
                _time_cell(
                    format_lap_time_s(total),
                    _delta_text(total - best_lap, lap_marks[row]),
                    lap_marks[row],
                    total,
                ),
            )
        # The last row, whatever the sort: the lap made of the best sectors.
        last = n_laps
        title = _Cell(tr("Theoretical best"), math.inf, pinned=True)
        title.setToolTip(title.text())
        bold = QFont(widget.font())
        bold.setBold(True)
        title.setFont(bold)
        title.setBackground(QColor(theme.current_skin().tile))
        widget.setItem(last, 0, title)
        for k in range(n_sectors):
            best = float(table.best[k])
            widget.setItem(
                last,
                k + 1,
                _time_cell(format_finite(best, digits=3), "", _TOTAL, math.inf, pinned=True),
            )
        theoretical = table.theoretical_best_s
        gap = theoretical - best_lap
        widget.setItem(
            last,
            n_sectors + 1,
            _time_cell(
                format_lap_time_s(theoretical),
                format_signed_delta_s(gap, fallback="") if gap < 0.0 else "",
                _TOTAL,
                math.inf,
                pinned=True,
            ),
        )

        header = widget.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        # In the order of the stint until a column title is clicked.
        header.setSortIndicator(0, Qt.SortOrder.AscendingOrder)
        widget.setSortingEnabled(True)
        widget.setCurrentItem(names[selected])
        self._loss.setText(_sector_loss_html(table, selected))
        self._loss.show()
        widget.show()
        widget.resizeRowsToContents()
        widget.fit_columns()

    def _draw(self, table: SectorTable) -> None:
        """Grouped bars: for each lap, what it lost to the best of each sector."""
        self._clear_plot()
        n_laps, n_sectors = table.times.shape
        lost = table.lost_s
        competing = np.asarray(table.competing, dtype=bool)
        # One lap has nothing to be compared with, and without a flying lap
        # there is no best to lose time to: no chart, rather than empty axes.
        if n_laps < 2 or not np.isfinite(lost).any():
            self._chart_box.hide()
            return
        rule = display_for(_LOST)
        # The scale is that of the laps that count; a lap from the grid
        # (seconds slower in its first sector) is cut off, not the others flattened.
        counted = lost[competing] if competing.any() else lost
        low, high = axis_range([(_LOST, counted)]) or (0.0, 1.0)
        # Keep the common zero and the outlier policy. When all flying laps
        # are close, let hundredths occupy more than a few pixels.
        peak = float(np.nanmax(counted))
        if 0 < peak <= 0.25:
            high = next(
                limit for limit in (0.01, 0.02, 0.05, 0.1, 0.2, 0.3) if limit >= peak * 1.15
            )

        bar_width = 0.8 / n_sectors
        x_lap = np.arange(n_laps, dtype=float)
        labelled = n_laps * n_sectors <= _MAX_BAR_LABELS
        # Use the chart order even when the table is sorted by a sector.
        self._chart_laps = table.laps
        self._chart_columns[tr("Lap")] = table.numbers
        self._chart_columns[tr("Counts for the best sectors")] = competing
        for index in range(n_sectors):
            colour = _sector_color(index)
            x = x_lap + (index - (n_sectors - 1) / 2.0) * bar_width
            heights = rule.shown(np.nan_to_num(lost[:, index], nan=0.0))
            self._chart_columns[f"S{index + 1} Δt [{rule.unit}]"] = heights
            # A lap that does not count is the ghost of a bar: an outline, barely filled.
            outline = pg.mkPen(colour, width=1.5)
            ghost = QColor(colour)
            ghost.setAlpha(_GHOST_ALPHA)
            bars = pg.BarGraphItem(
                x=x,
                height=heights,
                width=bar_width * 0.9,
                brushes=[
                    pg.mkBrush(colour) if counts else pg.mkBrush(ghost) for counts in competing
                ],
                pens=[
                    pg.mkPen(theme.current_skin().bg, width=1) if counts else outline
                    for counts in competing
                ],
            )
            self._plot.addItem(bars)
            self._dyn_items.append(bars)
            for row in range(n_laps):
                # A bar the scale cuts off says how tall it is, however many bars there are.
                if labelled or heights[row] > high or heights[row] < low:
                    self._label_bar(
                        float(x[row]), float(heights[row]), bool(competing[row]), (low, high)
                    )

        # The laps under their clusters, as the table names them.
        step = max(1, math.ceil(n_laps / _MAX_LAP_TICKS))
        ticks = [
            (float(x), f"L{number}")
            for x, number in list(zip(x_lap, table.numbers, strict=True))[::step]
        ]
        self._plot.getAxis("bottom").setTicks([ticks])
        # Centred, with room for a few laps more when there are only two or three.
        spare = max(_MIN_LAP_SLOTS - n_laps, 0) / 2.0
        self._plot.setXRange(-0.5 - spare, n_laps - 0.5 + spare, padding=0.02)
        self._plot.setYRange(low, high, padding=0)
        self._legend.setText(self._legend_html(n_sectors, hollow=not competing.all()))
        self._chart_box.show()

    def _label_bar(self, x: float, value: float, counts: bool, limits: tuple[float, float]) -> None:
        """Write on a bar what it stands for: the best, or the time lost."""
        low, high = limits
        if counts and value == 0.0:
            text, colour = tr("best"), theme.current_skin().good
        else:
            text = format_signed_delta_s(value)
            colour = theme.current_skin().ink if counts else theme.current_skin().soft
        # Over the bar; under the top of the chart when the bar reaches it,
        # on a ground of its own (the bar behind it may be narrower than the text).
        at = min(max(value, low), high)
        inside = at > low + 0.85 * (high - low)
        ground = QColor(theme.current_skin().paper)
        ground.setAlpha(_LABEL_GROUND_ALPHA if inside else 0)
        label = pg.TextItem(
            text, color=colour, anchor=(0.5, 0.0 if inside else 1.0), fill=pg.mkBrush(ground)
        )
        label.setFont(_difference_font(label.textItem.font()))
        label.setPos(x, at)
        self._plot.addItem(label, ignoreBounds=True)
        self._dyn_items.append(label)

    @staticmethod
    def _legend_html(n_sectors: int, *, hollow: bool) -> str:
        entries = [swatch_html(_sector_color(index), f"S{index + 1}") for index in range(n_sectors)]
        if hollow:
            entries.append(tr("outline: a lap that does not count for the best"))
        return " &nbsp;&nbsp; ".join(entries)


def _delta_text(delta_s: float, mark: str) -> str:
    """The difference to the best of the column; nothing on the best itself."""
    if mark == _BEST or not math.isfinite(delta_s):
        return ""
    return format_signed_delta_s(delta_s)


__all__ = [
    "SectorTable",
    "SectorsTab",
    "sector_table",
    "sector_tiles",
    "sectors_notes_html",
    "stint_view",
]
