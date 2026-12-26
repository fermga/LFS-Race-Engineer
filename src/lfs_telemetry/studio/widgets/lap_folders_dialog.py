"""The folders laps are kept in, for the user to see and arrange.

:class:`LapFoldersDialog` shows the workspace as a tree, with how many
captures each folder holds. The user makes and renames folders there, and
moves into them the laps selected in the lap list. Captures that are not in
the folder of their circuit and car can go to it in one go, once
:class:`TidyDialog` has shown what would move and where.

What goes where is decided, and done, by
:mod:`lfs_telemetry.telemetry.lap_folders`.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStyle,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...telemetry.catalog import CaptureInfo
from ...telemetry.lap_folders import (
    FolderMove,
    TidyPlan,
    folders_in,
    is_folder_name,
    lap_folder,
    move_files,
    plan_tidy,
    remove_spent,
    rename_folder,
)
from .. import theme
from ..i18n import tr
from ..signals import SignalBus
from .captures_dock import CapturesDock

#: The folders of a lap, as the texts that explain them show it.
EXAMPLE = str(lap_folder(Path(), "XFG", "BL1", "20261226-101530"))

_PATH = Qt.ItemDataRole.UserRole
_NOT_ALLOWED = ' \\ / : * ? " < > |'


def _inside(root: Path, folder: Path) -> str:
    """``folder`` from the workspace on; the workspace itself by its name."""
    return str(root.name or root if folder == root else folder.relative_to(root))


def _count(root: Path, captures: Iterable[CaptureInfo]) -> Counter[Path]:
    """How many captures there are in each folder and in the ones inside it."""
    counts: Counter[Path] = Counter()
    for info in captures:
        for folder in info.path.parents:
            counts[folder] += 1
            if folder == root:
                break
    return counts


def _why(error: OSError) -> str:
    if isinstance(error, FileExistsError):
        return tr("That name is already taken there.")
    return error.strerror or str(error)


def _table(*titles: str) -> QTreeWidget:
    """A list of folders whose first column takes the room there is."""
    table = QTreeWidget()
    table.setHeaderLabels(list(titles))
    table.setAlternatingRowColors(True)
    # An empty box is as dark as the list in some skins.
    theme.set_style(
        table, "QTreeView::indicator:unchecked { border: 1px solid @soft; border-radius: 3px; }"
    )
    header = table.header()
    header.setStretchLastSection(False)
    header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
    return table


def _paragraph(text: str = "", colour: str = "@soft") -> QLabel:
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    theme.set_style(label, f"color: {colour};")
    return label


class LapFoldersDialog(QDialog):
    """The folders of the workspace. Accepted: list the laps of :meth:`folder`."""

    #: The user wants another workspace.
    change_requested = Signal()

    def __init__(
        self, captures: CapturesDock, signals: SignalBus, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Lap folders"))
        self._captures = captures
        self._items: dict[Path, QTreeWidgetItem] = {}
        self._undo: dict[Path, Path] = {}

        self._place = QLineEdit()
        self._place.setReadOnly(True)
        self._place.setAccessibleName(tr("Lap folder"))
        change = self._button(tr("Change…"), self.change_requested.emit)
        place = QHBoxLayout()
        place.addWidget(self._place, 1)
        place.addWidget(change)

        self._tree = _table(tr("Folder"), tr("Captures"))
        self._tree.currentItemChanged.connect(self._update)
        actions = QVBoxLayout()
        self._new = self._button(tr("New folder…"), self._new_folder)
        self._rename = self._button(tr("Rename…"), self._rename_folder)
        self._move = self._button("", self._move_here)
        self._show = self._button(tr("Show its laps"), self.accept)
        self._open = self._button(tr("Open in Explorer"), self._open_folder)
        for button in (self._new, self._rename, self._move, self._show, self._open):
            actions.addWidget(button)
        actions.addStretch()
        middle = QHBoxLayout()
        middle.addWidget(self._tree, 1)
        middle.addLayout(actions)

        self._outside = _paragraph(colour="@ink")
        self._tidy = self._button(tr("Organise captures…"), self._organise)
        tidy = QHBoxLayout()
        tidy.addWidget(self._outside, 1)
        tidy.addWidget(self._tidy)

        self._said = _paragraph()
        self._undo_button = self._button(tr("Undo"), self._undo_move)
        self._undo_button.hide()
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        bottom = QHBoxLayout()
        bottom.addWidget(self._said, 1)
        bottom.addWidget(self._undo_button)
        bottom.addWidget(close)

        order = _paragraph(
            tr(
                "Each lap is saved here as soon as it ends, in the folder of its circuit, "
                "its car and the start of its stint, for example:"
            ),
            "@ink",
        )
        example = _paragraph(EXAMPLE, "@ink; font-weight: 600")

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(order)
        layout.addWidget(example)
        layout.addLayout(place)
        layout.addLayout(middle, 1)
        layout.addLayout(tidy)
        layout.addLayout(bottom)
        self.resize(720, 500)

        # A lap that ends, another workspace and what is done here all list again.
        signals.captures_refreshed.connect(self._fill)
        captures.indexing_finished.connect(self._fill)
        self._fill()

    def _button(self, text: str, action) -> QPushButton:
        button = QPushButton(text)
        button.setAutoDefault(False)
        button.clicked.connect(lambda: action())
        return button

    def folder(self) -> Path:
        """The folder chosen in the tree."""
        item = self._tree.currentItem()
        return item.data(0, _PATH) if item else self._captures.workspace_root()

    # ------------------------------------------------------------------
    # What is on show
    # ------------------------------------------------------------------

    def _fill(self, chosen: Path | None = None) -> None:
        """List the folders again, with the same one chosen and the same ones open."""
        root = self._captures.workspace_root()
        captures = self._captures.captures()
        if chosen is None:
            picked = self._captures.selected_paths()
            chosen = self.folder() if self._items else picked[0].parent if picked else root
        opened = [folder for folder, item in self._items.items() if item.isExpanded()]
        counts = _count(root, captures)
        icon = self.style().standardIcon(QStyle.StandardPixmap.SP_DirIcon)

        self._place.setText(str(root))
        self._place.setCursorPosition(0)
        self._tree.clear()
        self._items = {}
        for folder in (root, *folders_in(root)):
            item = QTreeWidgetItem([folder.name or str(folder), str(counts[folder])])
            item.setData(0, _PATH, folder)
            item.setIcon(0, icon)
            item.setTextAlignment(1, Qt.AlignmentFlag.AlignRight)
            if folder == root:
                self._tree.addTopLevelItem(item)
            else:
                self._items[folder.parent].addChild(item)
            self._items[folder] = item
        if root in opened:
            for folder in opened:
                if folder in self._items:
                    self._items[folder].setExpanded(True)
        else:
            self._tree.expandToDepth(1)  # the circuits and, in them, the cars
        item = self._items.get(chosen, self._items[root])
        self._tree.setCurrentItem(item)
        self._tree.scrollToItem(item)

        plan = plan_tidy(root, captures)
        outside = sum(len(move.files) for move in plan.moves)
        notes = []
        if outside:
            notes.append(
                tr("Captures outside the folder of their circuit and car: {n}.").format(n=outside)
            )
        if plan.leftovers:
            notes.append(_leftovers_text(plan))
        self._outside.setText("\n".join(notes))
        self._outside.setVisible(bool(notes))
        self._tidy.setVisible(bool(notes))
        # Until a capture is read, nobody knows where it belongs.
        self._tidy.setEnabled(not self._captures.is_indexing())
        self._update()

    def _update(self, *_args) -> None:
        folder = self.folder()
        picked = self._captures.selected_paths()
        self._rename.setEnabled(folder != self._captures.workspace_root())
        self._move.setText(
            tr("Move the selected lap here")
            if len(picked) == 1
            else tr("Move the {n} selected laps here").format(n=len(picked))
            if picked
            else tr("Move the selected laps here")
        )
        self._move.setEnabled(any(path.parent != folder for path in picked))
        self._move.setToolTip("" if picked else tr("Select laps in the lap list first."))
        item = self._tree.currentItem()
        self._show.setEnabled(item is not None and item.text(1) != "0")

    def _say(self, text: str, *, wrong: bool = False) -> None:
        theme.set_style(self._said, f"color: {'@warn' if wrong else '@soft'};")
        self._said.setText(text)
        self._undo_button.setVisible(bool(self._undo))

    # ------------------------------------------------------------------
    # What the user can do
    # ------------------------------------------------------------------

    def _ask_name(self, title: str, name: str = "") -> str | None:
        """A name for a folder, asked again while it is not one Windows takes."""
        while True:
            name, accepted = QInputDialog.getText(self, title, tr("Name of the folder:"), text=name)
            name = name.strip()
            if not accepted or is_folder_name(name):
                return name if accepted else None
            QMessageBox.information(
                self,
                title,
                tr("A folder cannot have that name. These are not allowed:") + _NOT_ALLOWED,
            )

    def _new_folder(self) -> None:
        name = self._ask_name(tr("New folder"))
        if name is None:
            return
        folder = self.folder() / name
        try:
            folder.mkdir()
        except OSError as exc:
            self._say(_why(exc), wrong=True)
        else:
            self._fill(folder)

    def _rename_folder(self) -> None:
        folder = self.folder()
        name = self._ask_name(tr("Rename folder"), folder.name)
        if name is None or name == folder.name:
            return
        try:
            moved = rename_folder(folder, name, [info.path for info in self._captures.captures()])
        except OSError as exc:
            self._say(_why(exc), wrong=True)
            return
        self._undo = {}
        self._say("")
        self._captures.relocate(moved)
        self._fill(folder.with_name(name))

    def _open_folder(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder())))

    def _move_here(self) -> None:
        folder = self.folder()
        self._carry_out(
            [(path, folder / path.name) for path in self._captures.selected_paths()],
        )

    def _organise(self) -> None:
        root = self._captures.workspace_root()
        plan = plan_tidy(root, self._captures.captures())
        dialog = TidyDialog(root, plan, self)
        if dialog.exec():
            self._carry_out(
                [pair for move in dialog.chosen() for pair in move.moves()], plan.leftovers
            )
        dialog.deleteLater()

    def _undo_move(self) -> None:
        self._carry_out(list(self._undo.items()))
        self._undo = {}
        self._undo_button.hide()

    def _carry_out(
        self, moves: Iterable[tuple[Path, Path]], leftovers: Iterable[Path] = ()
    ) -> None:
        root = self._captures.workspace_root()
        result = move_files(root, moves)
        for folder in leftovers:
            remove_spent(root, folder)
        self._undo = {target: source for source, target in result.moved.items()}
        self._captures.relocate(result.moved)
        said = tr("Files moved: {n}.").format(n=len(result.moved))
        if result.failed:
            why = _why(next(iter(result.failed.values())))
            said += " " + tr("Files not moved: {n}. {why}").format(n=len(result.failed), why=why)
        self._say(said, wrong=bool(result.failed))


def _leftovers_text(plan: TidyPlan) -> str:
    return tr("Folders without laps left by earlier versions: {n}.").format(n=len(plan.leftovers))


class TidyDialog(QDialog):
    """What would move and where, before anything does. It moves nothing itself."""

    def __init__(self, root: Path, plan: TidyPlan, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Organise captures"))
        self._plan = plan
        self._table = _table(tr("Folder now"), tr("Captures"), tr("Goes to"))
        self._table.setRootIsDecorated(False)
        self._table.setSelectionMode(QTreeWidget.SelectionMode.NoSelection)
        self._rows: list[tuple[QTreeWidgetItem, FolderMove]] = []
        for move in plan.moves:
            item = QTreeWidgetItem(
                [
                    _inside(root, move.source),
                    str(len(move.files)),
                    _inside(root, move.target),
                ]
            )
            item.setTextAlignment(1, Qt.AlignmentFlag.AlignRight)
            item.setToolTip(0, "\n".join(file.name for file in move.files))
            item.setCheckState(0, Qt.CheckState.Checked if move.ours else Qt.CheckState.Unchecked)
            self._table.addTopLevelItem(item)
            self._rows.append((item, move))

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self._accept = buttons.button(QDialogButtonBox.StandardButton.Ok)
        self._accept.setText(tr("Organise"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self._table.itemChanged.connect(self._update)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(
            _paragraph(
                tr(
                    "The marked captures go to the folder of their circuit, their car and the "
                    "start of their stint. Files keep their names and none is replaced. "
                    "Folders with a name of your own start unmarked."
                )
            )
        )
        layout.addWidget(self._table, 1)
        if plan.unknown:
            layout.addWidget(
                _paragraph(
                    tr("Captures that do not say their car or circuit, and stay: {n}.").format(
                        n=len(plan.unknown)
                    )
                )
            )
        if plan.leftovers:
            layout.addWidget(_paragraph(_leftovers_text(plan) + " " + tr("They will be removed.")))
        layout.addWidget(buttons)
        self.resize(700, 420)
        self._update()

    def chosen(self) -> list[FolderMove]:
        """The moves that are marked."""
        return [move for item, move in self._rows if item.checkState(0) == Qt.CheckState.Checked]

    def _update(self, *_args) -> None:
        self._accept.setEnabled(bool(self.chosen() or self._plan.leftovers))


__all__ = ["EXAMPLE", "LapFoldersDialog", "TidyDialog"]
