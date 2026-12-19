"""KPI tiles: the few numbers that answer "how did it go".

A tab used to open with a paragraph of numbers in mixed fonts that
nobody read. A number that answers a question belongs in a tile: a
small caption that says what it is, the value in large type, an optional
note under it (which lap, out of how many) and an optional level that
colours the value when there is a real threshold behind it.

:class:`TileRow` lays tiles side by side, all of one size, and wraps
them to a second line when the window is narrow. Both are plain Qt
widgets: no pyqtgraph, nothing of the telemetry.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QLabel,
    QLayout,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..theme import GRID_COLOR, KPI_LEVEL_COLORS, SECONDARY_TEXT_COLOR, TEXT_COLOR, TILE_COLOR
from ._format import EMDASH

# A tile is never narrower than this (the longest value, "+0.800 s/vuelta",
# fits, and four tiles fit across the tab of a window with its three panels
# open) nor wider than that (three tiles do not stretch across a monitor).
_TILE_MIN_WIDTH = 150
_TILE_MAX_WIDTH = 250
_SPACING = 6


class KpiTile(QFrame):
    """One figure: a small caption, a large value and an optional note."""

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("kpiTile")
        self.setStyleSheet(
            f"#kpiTile {{ background: {TILE_COLOR}; border: 1px solid {GRID_COLOR};"
            " border-radius: 4px; }"
        )
        self._title = QLabel(title, self)
        self._title.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR}; font-size: 8pt;")
        self._value = QLabel(EMDASH, self)
        self._note = QLabel("", self)
        self._note.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR}; font-size: 8pt;")
        for label in (self._title, self._value, self._note):
            label.setTextFormat(Qt.TextFormat.PlainText)
            # The row decides the width of a tile; a text that does not fit
            # is cut, it does not push the other tiles out of the window.
            label.setMinimumWidth(1)
        self._set_level(None)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 5)
        layout.setSpacing(0)
        layout.addWidget(self._title)
        layout.addWidget(self._value)
        layout.addWidget(self._note)

    def _set_level(self, level: str | None) -> None:
        colour = KPI_LEVEL_COLORS.get(level or "", TEXT_COLOR)
        self._value.setStyleSheet(f"color: {colour}; font-size: 13pt; font-weight: 600;")

    def set_value(self, text: str, note: str = "", level: str | None = None) -> None:
        """Show ``text`` (an em dash when empty), ``note`` under it, in the colour of ``level``.

        ``level``: ``None`` (neutral), ``"good"``, ``"warn"`` or ``"bad"``.
        """
        self._value.setText(text or EMDASH)
        self._note.setText(note)
        self._set_level(level)
        # What a narrow tile cuts can still be read.
        whole = f"{self._title.text()}: {self.value_text()}"
        self.setToolTip(f"{whole} ({self.note_text()})" if note else whole)

    def value_text(self) -> str:
        return self._value.text()

    def note_text(self) -> str:
        return self._note.text()


class TileRow(QWidget):
    """Tiles side by side, all the same height, wrapping to a second line
    when the window is narrow."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tiles: dict[str, KpiTile] = {}
        # What the grid was last laid out for: columns, tile width and tiles shown.
        self._laid_out: tuple[int, int, tuple[str, ...]] | None = None
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(_SPACING)
        # The tiles of one line are not the least width of the row: it wraps.
        self._grid.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def add_tile(self, key: str, title: str) -> KpiTile:
        """Add a tile after the ones there are; ``key`` finds it again."""
        if key in self._tiles:
            raise ValueError(f"there is a tile {key!r} already")
        tile = KpiTile(title, self)
        self._tiles[key] = tile
        self._arrange()
        return tile

    def tile(self, key: str) -> KpiTile:
        return self._tiles[key]

    def clear_values(self) -> None:
        """Every tile shows an em dash."""
        for tile in self._tiles.values():
            tile.set_value("")

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def columns(self) -> int:
        """Tiles per line at the present width."""
        return self._laid_out[0] if self._laid_out is not None else 0

    def _arrange(self) -> None:
        """Put the tiles that are not hidden in as many columns as fit."""
        shown = tuple(key for key, tile in self._tiles.items() if not tile.isHidden())
        width = max(self.width(), _TILE_MIN_WIDTH)
        columns = max(1, (width + _SPACING) // (_TILE_MIN_WIDTH + _SPACING))
        tile_width = min(_TILE_MAX_WIDTH, (width - (columns - 1) * _SPACING) // columns)
        wanted = (columns, tile_width, shown)
        if wanted == self._laid_out:
            return
        self._laid_out = wanted
        for tile in self._tiles.values():
            self._grid.removeWidget(tile)
        for column in range(self._grid.columnCount()):
            self._grid.setColumnStretch(column, 0)
        # One size for all: the width the row allows, the height of the tallest.
        tile_height = max((self._tiles[key].sizeHint().height() for key in shown), default=0)
        for index, key in enumerate(shown):
            tile = self._tiles[key]
            tile.setFixedSize(tile_width, tile_height)
            self._grid.addWidget(tile, index // columns, index % columns)
        # What is left over goes to the right of the last tile.
        self._grid.setColumnStretch(columns, 1)
        # Now, not at the next turn of the event loop: a hidden tile leaves
        # no hole on screen in between.
        self._grid.activate()

    def minimumSizeHint(self) -> QSize:
        # One tile wide: the row can always be made narrower, and wraps.
        return QSize(_TILE_MIN_WIDTH, super().minimumSizeHint().height())

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._arrange()

    def event(self, event: QEvent) -> bool:
        # A tile that was hidden or shown asks its parent for a new layout.
        if event.type() == QEvent.Type.LayoutRequest:
            self._arrange()
        return super().event(event)


__all__ = ["KpiTile", "TileRow"]
