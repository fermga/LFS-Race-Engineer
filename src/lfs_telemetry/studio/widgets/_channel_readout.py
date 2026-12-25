"""Sample values of the active workbook card at the shared chart cursor."""

from __future__ import annotations

import math
from collections.abc import Sequence

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QSizePolicy,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...telemetry import LapTelemetry
from .. import theme
from ..charts import LapArrayCache, lap_display_names
from ..i18n import channel_label, tr
from ..theme import trace_color
from ._analysis_values import LapReading
from ._format import EMDASH
from ._info_button import InfoButton
from ._type import installed_family, tabular_font
from .capture_bar import ElidedLabel


class ChannelReadout(QWidget):
    """Compare the nearest recorded samples without touching the plotted selection."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._laps: list[LapTelemetry] = []
        self._cache = LapArrayCache()
        self._columns: list[str] = []
        self._rows: list[QTreeWidgetItem] = []
        self._position: tuple[str, float] | None = None

        self._title = ElidedLabel(parent=self)
        self._title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        theme.set_style(self._title, "color: @accent; font-weight: 600;")
        self._pick = QComboBox(self)
        self._pick.setAccessibleName(tr("Read lap"))
        self._pick.currentIndexChanged.connect(self._select_lap)
        self._pick.setMinimumContentsLength(4)
        head = QHBoxLayout()
        head.setSpacing(5)
        head.addWidget(self._title, 1)
        head.addWidget(self._pick)
        head.addWidget(
            InfoButton(
                tr("Cursor readings"),
                tr(
                    "Move over a graph or use map playback. Each column shows the nearest "
                    "sample at this distance or time. L1 is the reference. Choose a lap to "
                    "compare without changing the curves. Values keep their units even on "
                    "a 0–1 plot. A dash means there is no sample."
                ),
            )
        )

        self._table = QTreeWidget(self)
        self._table.setAccessibleName(tr("Cursor readings"))
        self._table.setColumnCount(3)
        self._table.setRootIsDecorated(False)
        self._table.setAlternatingRowColors(True)
        self._table.setUniformRowHeights(True)
        self._table.setSelectionMode(QTreeWidget.SelectionMode.NoSelection)
        self._table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        theme.set_style(
            self._table,
            """
            QTreeWidget { border: 1px solid @line; background: @panel;
                alternate-background-color: @base; }
            QTreeWidget::item { padding: 2px 3px; }
            QHeaderView::section { color: @soft; background: @strip; padding: 3px; }
        """,
        )
        header = self._table.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in (1, 2):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            self._table.headerItem().setTextAlignment(
                col, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
        self._digits = self._digit_font()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addLayout(head)
        layout.addWidget(self._table)
        self.hide()

        theme.on_skin_change(self._apply_skin)

    @staticmethod
    def _digit_font() -> QFont:
        family = installed_family(theme.current_skin().digits)
        return tabular_font(QFont(family, 10, QFont.Weight.DemiBold))

    def _apply_skin(self) -> None:
        self._digits = self._digit_font()
        for row in self._rows:
            for column in (1, 2):
                row.setFont(column, self._digits)
        self._fit_digits()
        self._select_lap()

    def set_laps(self, laps: Sequence[LapTelemetry]) -> None:
        if len(laps) == len(self._laps) and all(
            a is b for a, b in zip(laps, self._laps, strict=True)
        ):
            return
        selected = self._pick.currentData()
        self._cache = LapArrayCache()
        self._laps = list(laps)
        self._position = None
        self._pick.blockSignals(True)
        self._pick.clear()
        names = lap_display_names(laps)
        for i, lap in enumerate(laps[1:], start=1):
            self._pick.addItem(f"L{i + 1}", id(lap))
            self._pick.setItemData(i - 1, names[i], Qt.ItemDataRole.ToolTipRole)
            if selected == id(lap):
                self._pick.setCurrentIndex(i - 1)
        self._pick.blockSignals(False)
        self._pick.setVisible(len(laps) > 2)
        self._table.setColumnHidden(2, len(laps) < 2)
        self._table.headerItem().setToolTip(1, names[0] if names else "")
        self._select_lap()
        self.setVisible(bool(self._columns and self._laps))

    def set_card(self, title: str, columns: Sequence[str]) -> None:
        self._title.setText(title)
        if list(columns) == self._columns:
            return
        self._columns = list(columns)
        self._rows.clear()
        self._table.clear()
        for column in columns:
            row = QTreeWidgetItem(self._table, [channel_label(column), EMDASH, EMDASH])
            self._rows.append(row)
            row.setToolTip(0, f"{channel_label(column)} · {column}")
            for i in (1, 2):
                row.setFont(i, self._digits)
                row.setTextAlignment(i, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._select_lap()
        self.setVisible(bool(self._columns and self._laps))
        if self._columns:
            self._fit_rows()

    def _fit_rows(self) -> None:
        row = self._table.sizeHintForRow(0)
        self._table.setFixedHeight(
            self._table.header().sizeHint().height()
            + 2 * self._table.frameWidth()
            + row * len(self._columns)
        )

    def _select_lap(self) -> None:
        index = self._pick.currentIndex() + 1
        self._table.headerItem().setText(1, "L1" + (tr(" (ref)") if index else ""))
        self._table.headerItem().setText(2, self._pick.currentText())
        self._table.headerItem().setToolTip(
            2, self._pick.currentData(Qt.ItemDataRole.ToolTipRole) or ""
        )
        for row in self._rows:
            row.setForeground(1, QColor(trace_color(0)))
            row.setForeground(2, QColor(trace_color(index)))
        self._refresh()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit_digits()

    def _fit_digits(self) -> None:
        digits = QFontMetrics(self._digits)
        width = min(digits.horizontalAdvance("−888.888 km/h") + 16, self.width() // 3)
        self._table.setColumnWidth(1, width)
        self._table.setColumnWidth(2, width)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._columns:
            self._fit_rows()
        self._refresh()

    def set_cursor(self, kind: str, x: float | None) -> None:
        # Keep the last marked point when moving to the lap selector.
        self._position = (kind, x) if x is not None and math.isfinite(x) else None
        if self.isVisible():
            self._refresh()

    def _refresh(self) -> None:
        header = self._table.headerItem()
        if self._position is None:
            header.setText(0, tr("At cursor"))
        else:
            kind, x = self._position
            header.setText(0, f"{x:.1f} m" if kind == "distance" else f"{x:.3f} s")
        for col, index in ((1, 0), (2, self._pick.currentIndex() + 1)):
            if index >= len(self._laps) or self._table.isColumnHidden(col):
                continue
            reading = None
            if self._position is not None:
                reading = LapReading(self._cache, self._laps[index], *self._position)
            for column, row in zip(self._columns, self._rows, strict=True):
                text = reading.value(column, detail=True) if reading else EMDASH
                if row.text(col) != text:
                    row.setText(col, text)
                    row.setToolTip(col, text)
