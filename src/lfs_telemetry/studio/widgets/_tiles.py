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
    QHBoxLayout,
    QLabel,
    QLayout,
    QSizePolicy,
    QWidget,
)

from .. import theme
from ..i18n import tr
from ..studio_styles import tile_sheet
from ._format import EMDASH, MINUS
from ._info_button import InfoButton
from ._session_help import session_help
from ._type import installed_family, tabular_font

# A tile is never narrower than this (the longest value, "+0.800 s/vuelta",
# fits, and four tiles fit across the tab of a window with its three panels
# open) nor wider than that (three tiles do not stretch across a monitor).
_TILE_MIN_WIDTH = 144
_TILE_MAX_WIDTH = 250
_SPACING = 6


class KpiTile(QFrame):
    """One figure: a small caption, a large value and an optional note."""

    def __init__(
        self,
        title: str,
        parent: QWidget | None = None,
        *,
        help_text: str = "",
        key: str = "",
        index: int = 0,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("kpiTile")
        self._key = key
        self._index = index
        self._level: str | None = None
        self._timed = False
        self._title = QLabel(title, self)
        self._title.setObjectName("kpiCaption")
        self._title.setWordWrap(True)
        self._value = QLabel(EMDASH, self)
        self._context = QLabel("", self)
        self._context.setObjectName("kpiNote")
        self._context.hide()
        self._note = QLabel("", self)
        self._note.setObjectName("kpiNote")
        self._note.setWordWrap(True)
        self._change = QLabel("", self)
        self._change.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._change.hide()
        for label in (self._value, self._note, self._change, self._context):
            label.setFont(tabular_font(label.font()))
        for label in (self._title, self._value, self._context, self._note, self._change):
            label.setTextFormat(Qt.TextFormat.PlainText)
            # The row decides the width. Long captions and notes can wrap
            # without pushing other tiles out of the window.
            label.setMinimumWidth(1)

        layout = self._rows = QGridLayout(self)
        layout.setContentsMargins(8, 5, 8, 6)
        layout.setSpacing(0)
        heading = self._heading = QHBoxLayout()
        heading.setSpacing(2)
        heading.addWidget(self._title, 1)
        if help_text:
            heading.addWidget(
                InfoButton(title, lambda: self._explanation(help_text), self._readout)
            )
        layout.addLayout(heading, 0, 0)
        main = QHBoxLayout()
        main.setSpacing(3)
        main.addWidget(self._value, 1)
        main.addWidget(self._context)
        layout.addLayout(main, 1, 0)
        details = self._details = QHBoxLayout()
        details.setSpacing(3)
        details.addWidget(self._note, 1)
        details.addWidget(self._change)
        layout.addLayout(details, 2, 0)
        self._apply_skin()
        theme.on_skin_change(self._apply_skin)

    def caption_heights(self, width: int) -> tuple[int, int]:
        """Room for each wrapped line alongside its help button or timed change."""
        margins = self._rows.contentsMargins()
        inner = width - margins.left() - margins.right() - self.frameWidth() * 2
        return self._heading.heightForWidth(inner), self._details.heightForWidth(inner)

    def align_captions(self, title: int, note: int) -> None:
        if self._rows.rowMinimumHeight(0) != title:
            self._rows.setRowMinimumHeight(0, title)
        if self._rows.rowMinimumHeight(2) != note:
            self._rows.setRowMinimumHeight(2, note)

    def _apply_skin(self) -> None:
        # Standalone tools use the legacy application sheet without Studio rules.
        if theme.current_skin().key == "classic":
            self.setStyleSheet(tile_sheet(theme.current_skin()))
        elif self.styleSheet():
            self.setStyleSheet("")
        self._apply_values()

    def _apply_values(self) -> None:
        skin = theme.current_skin()
        colour = skin.ink
        if self._key == "lap" or skin.key in {"neon", "aurora", "carbon"}:
            colour = skin.accent
        if skin.key == "aurora" and self._index >= 3:
            colour = "#6046b6" if skin.light else "#ac9aff"
        if self._level and self._level in theme.KPI_LEVEL_COLORS:
            colour = getattr(skin, self._level)
        style = "font-style: italic;" if skin.key in {"nineties", "single", "voltage"} else ""
        family = skin.clock if skin.race and self._key == "lap" else skin.figures
        sheet = (
            f'color: {colour}; font-family: "{installed_family(family)}"; '
            f"font-size: 14pt; font-weight: 600; {style}"
        )
        if self._value.styleSheet() != sheet:
            self._value.setStyleSheet(sheet)
        change = self._change.text()
        if change:
            delta = skin.soft
            if self._timed:
                delta = skin.good if change.startswith(MINUS) else skin.bad
                if skin.key == "classic":
                    delta = theme.MAP_GAIN_COLOR if change.startswith(MINUS) else "#ff8087"
            weight = 700 if self._timed else 600
            sheet = f"color: {delta}; font-weight: {weight}; font-size: 9pt;"
            if self._change.styleSheet() != sheet:
                self._change.setStyleSheet(sheet)

    def set_value(
        self,
        text: str,
        note: str = "",
        level: str | None = None,
        *,
        change: str = "",
        timed: bool = False,
        context: str = "",
    ) -> None:
        """Show ``text`` (an em dash when empty), ``note`` under it, in the colour of ``level``.

        ``level``: ``None`` (neutral), ``"good"``, ``"warn"`` or ``"bad"``.
        """
        self._value.setText(text or EMDASH)
        self._context.setText(context)
        self._context.setVisible(bool(context))
        self._note.setText(note)
        self._change.setText(change)
        self._change.setVisible(bool(change))
        self._timed = timed
        self._level = level
        self._apply_values()
        self.setAccessibleName(f"{self._title.text()}: {self._readout()}")

    def _explanation(self, help_text: str) -> str:
        if not self._change.text().startswith(("+", "−")):
            return help_text
        detail = (
            tr(
                "The difference from the reference is in percentage points. For example, 62% against 64% gives −2 pp."
            )
            if self._change.text().endswith(tr("pp"))
            else tr("The signed difference is the selected lap minus the reference.")
        )
        return f"{help_text}\n\n{detail}"

    def _readout(self) -> str:
        return "  ·  ".join(
            filter(
                None,
                (self.value_text(), self._context.text(), self.note_text(), self._change.text()),
            )
        )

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
        # A change in the note can change the height even at the same width.
        self._laid_out: tuple[int, int, int, tuple[str, ...]] | None = None
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(_SPACING)
        # Leave spare pixels below the grid instead of stretching one line.
        self._grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        # The tiles of one line are not the least width of the row: it wraps.
        self._grid.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def add_tile(self, key: str, title: str, help_text: str = "") -> KpiTile:
        """Add a tile after the ones there are; ``key`` finds it again."""
        if key in self._tiles:
            raise ValueError(f"there is a tile {key!r} already")
        tile = KpiTile(
            title, self, help_text=help_text or session_help(title), key=key, index=len(self._tiles)
        )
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
        columns = min(columns, max(1, len(shown)))
        # Balance partial lines. Six figures in a narrow pane should form
        # two rows of three instead of stranding the last one on its own.
        if columns > 2 and len(shown) == columns + 1:
            columns = (len(shown) + 1) // 2
        tile_width = min(_TILE_MAX_WIDTH, (width - (columns - 1) * _SPACING) // columns)
        # Reserve the same space above and below each value, even when
        # the longest title and the longest note are on different tiles.
        heights = [self._tiles[key].caption_heights(tile_width) for key in shown]
        title_height = max((title for title, _ in heights), default=0)
        note_height = max((note for _, note in heights), default=0)
        for key in shown:
            self._tiles[key].align_captions(title_height, note_height)
        tile_height = max((self._tiles[key].heightForWidth(tile_width) for key in shown), default=0)
        wanted = (columns, tile_width, tile_height, shown)
        if wanted == self._laid_out:
            return
        self._laid_out = wanted
        for tile in self._tiles.values():
            self._grid.removeWidget(tile)
        for column in range(self._grid.columnCount()):
            self._grid.setColumnStretch(column, 0)
        # One size for all: the width the row allows, the height of the tallest.
        for index, key in enumerate(shown):
            tile = self._tiles[key]
            tile.setFixedWidth(tile_width)
            tile.setMinimumHeight(tile_height)
            self._grid.addWidget(tile, index // columns, index % columns)
        # What is left over goes to the right of the last tile.
        self._grid.setColumnStretch(columns, 1)
        # Now, not at the next turn of the event loop: a hidden tile leaves
        # no hole on screen in between.
        self._grid.activate()

    def sizeHint(self) -> QSize:
        # A page that hasn't been displayed yet starts at 100 px wide.
        # Its provisional column of tiles must not set the window height.
        size = super().sizeHint()
        if not self.isVisible():
            size.setHeight(0)
        return size

    def minimumSizeHint(self) -> QSize:
        # One tile wide: the row can always be made narrower, and wraps.
        return QSize(_TILE_MIN_WIDTH, self.sizeHint().height())

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._arrange()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        # A parent can cache the zero height reported while hidden.
        self.updateGeometry()

    def event(self, event: QEvent) -> bool:
        # A tile that was hidden or shown asks its parent for a new layout.
        if event.type() == QEvent.Type.LayoutRequest:
            self._arrange()
        return super().event(event)


__all__ = ["KpiTile", "TileRow"]
