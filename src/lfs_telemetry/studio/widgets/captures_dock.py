"""Captures dock: searchable, sortable, multi-selectable list of captures.

Listing the workspace never reads a capture on the GUI thread. A refresh
asks the catalog what it already knows (its index and the preamble of
new files, see :mod:`lfs_telemetry.telemetry.catalog`) and shows that at
once; captures that still have to be read get a placeholder row and are
read by a worker thread, which fills the rows in as it goes and leaves
the result in the index for the next time.

While that worker reads, Python's automatic garbage collector is switched
off (:mod:`lfs_telemetry.studio.worker_gc`): a collection that started on
the worker would destroy Qt objects there. The window that owns the dock
calls :meth:`CapturesDock.shutdown` when it closes.
"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Mapping
from pathlib import Path

from PySide6.QtCore import (
    QCoreApplication,
    QEventLoop,
    QItemSelection,
    QItemSelectionModel,
    QObject,
    QPersistentModelIndex,
    QPoint,
    QRunnable,
    QSortFilterProxyModel,
    Qt,
    QThreadPool,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QColor,
    QDesktopServices,
    QKeySequence,
    QPainter,
    QPen,
    QShortcut,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QStyle,
    QTableView,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from ...lfs_paths import settings as app_settings
from ...telemetry.catalog import CaptureInfo, index_captures, relocate
from .. import theme
from ..i18n import tr
from ..models import CapturesTableModel
from ..signals import SignalBus
from ..theme import trace_color
from ..worker_gc import GcPause
from ..workspace_state import WorkspaceState

#: Settings key of the laps fixed as reference: a JSON object, one file
#: per car and track (``"XFG|BL1": "<path>"``).
SETTINGS_REFERENCE_LAPS = "captures/reference_laps"

#: How long a selection the user is making must stay unchanged before
#: ``laps_selected`` is emitted (milliseconds). A selection made by code
#: (:meth:`CapturesDock.select_paths`) is announced at once.
SELECTION_SETTLE_MS = 100


class _CaptureChecks(QHeaderView):
    """Keep the checkboxes in sight even when the file column scrolls away.

    Clicking a box toggles just that lap. The view selection is the
    only checked state, so keyboard and pointer selections stay in sync.
    """

    def __init__(self, view: QTableView) -> None:
        super().__init__(Qt.Orientation.Vertical, view)
        self._view = view
        self._pressed = QPersistentModelIndex()
        self.setFixedWidth(30)
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)

    def paintSection(self, painter, rect, logicalIndex) -> None:
        checked = self._view.selectionModel().isRowSelected(logicalIndex)
        palette = self._view.palette()
        base = palette.alternateBase() if logicalIndex % 2 else palette.base()
        painter.fillRect(rect, palette.highlight() if checked else base)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(rect.center())
        painter.setPen(QColor(trace_color(0) if checked else theme.current_skin().soft))
        painter.setBrush(QColor(trace_color(0) if checked else theme.current_skin().panel))
        painter.drawRoundedRect(-8, -8, 16, 16, 3, 3)
        if checked:
            painter.setPen(QPen(QColor(theme.current_skin().panel), 2))
            painter.drawPolyline([QPoint(-4, 0), QPoint(-1, 3), QPoint(4, -3)])
        painter.restore()

    def mousePressEvent(self, event) -> None:
        row = self.logicalIndexAt(event.position().toPoint())
        if event.button() == Qt.MouseButton.LeftButton and row >= 0:
            self._view.setFocus(Qt.FocusReason.MouseFocusReason)
            # Do not scroll horizontally back to the file column.
            index = self._view.model().index(row, max(0, self._view.columnAt(0)))
            self._pressed = QPersistentModelIndex(index)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        start = self._pressed
        self._pressed = QPersistentModelIndex()
        point = event.position().toPoint()
        if (
            not start.isValid()
            or not self.viewport().rect().contains(point)
            or self.logicalIndexAt(point) != start.row()
        ):
            return
        flags = QItemSelectionModel.SelectionFlag
        selection = self._view.selectionModel()
        index = self._view.model().index(start.row(), start.column())
        selection.setCurrentIndex(index, flags.NoUpdate)
        selection.select(index, flags.Toggle | flags.Rows)


class _IndexSignals(QObject):
    """Results of the background reading, delivered on the GUI thread."""

    indexed = Signal(int, object, object)  # (run, Path, CaptureInfo | None)
    finished = Signal(int)  # (run)


class _IndexTask(QRunnable):
    """Reads the captures the catalog does not know yet (worker thread)."""

    def __init__(
        self,
        run_id: int,
        paths: list[Path],
        signals: _IndexSignals,
        stop: threading.Event,
        closing: threading.Event,
    ) -> None:
        super().__init__()
        self.setAutoDelete(True)
        self._run_id = run_id
        self._paths = paths
        self._signals = signals
        self._stop = stop  # this run was superseded by a newer listing
        self._closing = closing  # the dock is going away

    def _emit(self, signal, *args) -> None:
        try:
            signal.emit(*args)
        except RuntimeError:
            # The dock (and its signal object) was deleted meanwhile.
            self._closing.set()

    def run(self) -> None:
        def report(path: Path, info: CaptureInfo | None) -> None:
            self._emit(self._signals.indexed, self._run_id, path, info)

        def should_stop() -> bool:
            return self._stop.is_set() or self._closing.is_set()

        try:
            index_captures(self._paths, on_result=report, should_stop=should_stop)
        finally:
            self._emit(self._signals.finished, self._run_id)


class CapturesDock(QWidget):
    """Workspace browser. Multi-select → ``signals.laps_selected``.

    ``laps_selected`` carries the selected paths and is emitted only when
    they are not the ones already announced: once the selection has been
    still for :data:`SELECTION_SETTLE_MS` when the user changes it in the
    table, at once when code changes it with :meth:`select_paths`.
    """

    open_folder_requested = Signal()
    #: The user wants the folders of the workspace, to move the selected laps.
    folders_requested = Signal()
    selection_count_changed = Signal(int)
    indexing_finished = Signal()

    def __init__(
        self,
        workspace: WorkspaceState,
        signals: SignalBus,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._workspace = workspace
        self._signals = signals

        self._model = CapturesTableModel(self)
        self._proxy = QSortFilterProxyModel(self)
        self._proxy.setSourceModel(self._model)
        self._proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._proxy.setFilterKeyColumn(-1)  # any column
        self._proxy.setSortRole(CapturesTableModel.SortRole)  # numbers as numbers

        self._view = QTableView(self)
        self._view.setModel(self._proxy)
        self._view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._view.setSortingEnabled(True)
        self._view.setAlternatingRowColors(True)
        self._view.setShowGrid(False)
        self._checks = _CaptureChecks(self._view)
        self._view.setVerticalHeader(self._checks)
        self._view.setCornerButtonEnabled(False)
        self._view.setAccessibleDescription(
            tr(
                "Click a row to select one capture. Use the boxes or Space to add or remove captures."
            )
        )
        toggle = QShortcut(QKeySequence(Qt.Key.Key_Space), self._view)
        toggle.setContext(Qt.ShortcutContext.WidgetShortcut)
        toggle.activated.connect(self._toggle_current)
        self._view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        # Keep lap time beside the filename, even in a narrow pinned list.
        self._view.horizontalHeader().moveSection(5, 1)
        self._view.horizontalHeader().setStretchLastSection(False)
        self._view.horizontalHeader().setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        )
        # The user's selection changes are announced once they settle:
        # dragging over ten rows is one selection, not ten.
        # The laps fixed as reference, by car and track (see ``set_reference``).
        self._references: dict[str, Path] = self._load_references()
        self._model.set_reference_paths(list(self._references.values()))
        self._view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._view.customContextMenuRequested.connect(self._on_context_menu)

        self._ordered: list[Path] = []
        self._announced: list[Path] = []
        self._selection_timer = QTimer(self)
        self._selection_timer.setSingleShot(True)
        self._selection_timer.setInterval(SELECTION_SETTLE_MS)
        self._selection_timer.timeout.connect(self._announce_selection)
        self._view.selectionModel().selectionChanged.connect(self._on_selection_changed)

        # Show the location even after a status message has replaced it.
        self._folder_button = QPushButton(tr("Open folder…"), self)
        self._folder_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon))
        self._folder_button.setCursor(Qt.CursorShape.PointingHandCursor)
        theme.set_style(self._folder_button, "QPushButton { color: @blue; font-weight: 600; }")
        self._folder_button.setToolTip(
            tr("Find lap CSVs in this folder and its subfolders. New captures go here too.")
        )
        self._folder_button.clicked.connect(self.open_folder_requested)
        self._folder_path = QLineEdit(self)
        self._folder_path.setReadOnly(True)
        self._folder_path.setAccessibleName(tr("Lap folder"))
        theme.set_style(self._folder_path, "color: @soft; border: 0;")
        self._folders = QPushButton(self)
        self._folders.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogNewFolder)
        )
        self._folders.setCursor(Qt.CursorShape.PointingHandCursor)
        self._folders.setAccessibleName(tr("Lap folders…"))
        self._folders.setToolTip(
            tr("See the folders laps are saved in, create others and move laps between them.")
        )
        self._folders.clicked.connect(self.folders_requested)
        folder_row = QHBoxLayout()
        folder_row.addWidget(self._folder_button)
        folder_row.addWidget(self._folder_path, 1)
        folder_row.addWidget(self._folders)

        # Search box.
        self._search = QLineEdit(self)
        self._search.setPlaceholderText(tr("Filter (file, car, track)…"))
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self._proxy.setFilterFixedString)
        self._empty = QLabel(self)
        self._empty.setWordWrap(True)
        self._empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        theme.set_style(self._empty, "color: @soft; padding: 8px;")
        self._search.textChanged.connect(self._update_empty)

        # Toolbar (refresh + counter). The action is public: it is the one
        # owner of F5, and the main window puts this same action in its
        # File menu (two actions with one shortcut cancel each other out).
        self._toolbar = QToolBar(self)
        self.refresh_action = QAction(tr("Refresh Captures"), self)
        self.refresh_action.setIconText(tr("Refresh"))  # the short text of the toolbar button
        self.refresh_action.setShortcut("F5")
        self.refresh_action.triggered.connect(self.refresh)
        self._toolbar.addAction(self.refresh_action)
        self._toolbar.addSeparator()
        self._summary_button = QPushButton(tr("0 captures"), self)
        self._summary_button.setFlat(True)
        self._summary_button.setEnabled(False)
        self._toolbar.addWidget(self._summary_button)

        bar = QHBoxLayout()
        bar.setContentsMargins(0, 0, 0, 0)
        bar.addWidget(self._toolbar, 0)
        bar.addWidget(self._search, 1)

        self._select_visible = QPushButton(self)
        self._select_visible.clicked.connect(self._view.selectAll)
        self._clear_selection = QPushButton(tr("Clear selection"), self)
        self._clear_selection.clicked.connect(self._view.clearSelection)
        self._selection_count = QLabel(self)
        theme.set_style(self._selection_count, "color: @soft;")
        controls = QHBoxLayout()
        controls.setSpacing(4)
        for button in (self._select_visible, self._clear_selection):
            button.setStyleSheet("QPushButton { padding: 3px 6px; }")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            controls.addWidget(button)
        controls.addStretch(1)
        controls.addWidget(self._selection_count)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)
        layout.addLayout(folder_row)
        layout.addLayout(bar)
        layout.addLayout(controls)
        layout.addWidget(self._empty, 1)
        layout.addWidget(self._view, 1)

        # Background reading of the captures the catalog does not know.
        self._index_pool = QThreadPool(self)
        self._index_pool.setMaxThreadCount(1)
        self._index_signals = _IndexSignals(self)
        self._index_signals.indexed.connect(self._on_indexed)
        self._index_signals.finished.connect(self._on_index_finished)
        self._index_run = 0
        self._index_stop: threading.Event | None = None
        self._index_closing = threading.Event()
        self._pending_files: set[Path] = set()
        # Tasks handed to the pool that have not reported back, whatever
        # their run: while there is one, no garbage collection (it would
        # start on the worker and destroy Qt objects there).
        self._index_tasks = 0
        self._gc_pause = GcPause()
        self._columns_sized = False
        self._listed_root: Path | None = None
        app = QCoreApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self.shutdown)
        # No reference to ``self`` here: this runs while it is being destroyed.
        self.destroyed.connect(
            lambda *_, closing=self._index_closing, pause=self._gc_pause: (
                closing.set(),
                pause.release(),
            )
        )

        self.refresh()

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def refresh(self) -> None:
        """List the workspace again, keeping the rows of files that are still there.

        Updating the table in place preserves the selection on F5 and
        when a lap arrives. Only changed files need to be reloaded.
        Switching folders clears the old selection before the rescan
        reaches the panels, even for paths common to both folders.
        """
        root = Path(self._workspace.workspace)
        moved = self._listed_root is not None and root != self._listed_root
        if moved:
            # A filter for the previous track could hide every new file.
            self._search.clear()
            # A parent folder can contain the very same rows. Changing
            # workspace also starts a new selection in that case.
            self._view.clearSelection()
        self._folder_path.setText(str(root))
        self._folder_path.setToolTip(str(root))
        self._listed_root = root
        self._model.set_root(root)
        scan = self._workspace.scan()
        self._model.sync(scan.captures)
        self._start_indexing(scan.pending)
        self._recheck_references()
        self._update_summary()
        if moved:
            self.flush_selection()
        elif self._announced and self._announced == self._ordered:
            # The pinned file may have appeared or gone away since the last scan.
            self._signals.set_reference_lap(self._reference_in_force(self._announced))
        self._signals.captures_refreshed.emit()
        if not self._columns_sized and self._model.rowCount():
            # Once: after that the widths are the user's.
            self._view.resizeColumnsToContents()
            self._columns_sized = True

    def workspace_root(self) -> Path:
        """The folder being listed."""
        return self._listed_root or self._workspace.workspace

    def captures(self) -> list[CaptureInfo]:
        """Every capture in the workspace, whatever the filter shows."""
        return self._model.captures()

    def show_folder(self, folder: Path) -> None:
        """Leave in the list what is in ``folder``: its path goes in the filter."""
        self._search.setText(self._model.folder_text(folder))

    def relocate(self, moved: Mapping[Path, Path]) -> None:
        """Files were moved (``{old path: new path}``): follow them.

        The laps selected and the ones fixed as reference are still the
        same, and nobody is asked to load a path that is gone.
        """
        picked = [moved.get(path, path) for path in self.selected_paths()]
        relocate(moved)
        if any(path in moved for path in self._references.values()):
            self._references = {
                key: moved.get(path, path) for key, path in self._references.items()
            }
            self._save_references()
        self.refresh()
        if picked and not all(self._on_show(path) for path in picked):
            # The filter was written for where they were: «Show only its
            # folder» leaves the path of the folder in it. A hidden row
            # cannot be selected, so the list shows where they are now, or
            # everything when they went to more than one folder.
            folders = {path.parent for path in picked}
            if len(folders) == 1:
                self.show_folder(folders.pop())
            else:
                self._search.clear()
        self.select_paths(picked)

    def _on_show(self, path: Path) -> bool:
        """Whether the filter leaves the row of ``path`` in the list."""
        row = self._model.row_of(path)
        return row >= 0 and self._proxy.mapFromSource(self._model.index(row, 0)).isValid()

    def focus_search(self) -> None:
        self._search.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self._search.selectAll()

    def search_in_progress(self) -> bool:
        return self._search.hasFocus() and bool(self._search.text())

    def drawer_height(self) -> int:
        """Fit short lists. Keep space for filtering without jumping under the pointer."""
        rows = min(13, max(3, self._model.rowCount()))
        return 175 + rows * self._checks.defaultSectionSize()

    def selected_paths(self) -> list[Path]:
        """The selection in picking order, independent of the current sort."""
        return list(self._ordered)

    def select_paths(self, paths: list[Path]) -> int:
        """Select the rows of *paths* (and scroll to the first); return how many.

        A selection made by code is one change, not a drag: it is
        announced before this returns (``laps_selected``, unless the
        selection is the one already announced), so the caller can go on
        to use the laps and whoever listens has them at once.
        """
        selection = QItemSelection()
        first = None
        ordered = []
        # Restore the original order, including whichever lap led the
        # comparison, independently of the catalog's order on disk.
        for row in dict.fromkeys(self._model.row_of(path) for path in paths):
            if row < 0:
                continue
            proxy_idx = self._proxy.mapFromSource(self._model.index(row, 0))
            if not proxy_idx.isValid():
                continue
            selection.select(proxy_idx, proxy_idx)
            first = first or proxy_idx
            ordered.append(Path(proxy_idx.data(self._model.PathRole)))
        flags = (
            QItemSelectionModel.SelectionFlag.ClearAndSelect
            | QItemSelectionModel.SelectionFlag.Rows
        )
        self._view.selectionModel().select(selection, flags)
        self._ordered = ordered
        if first is not None:
            self._view.selectionModel().setCurrentIndex(
                first, QItemSelectionModel.SelectionFlag.NoUpdate
            )
            self._view.scrollTo(first)
        self.flush_selection()
        return len(ordered)

    def flush_selection(self) -> None:
        """Announce the current selection now, without waiting for it to settle.

        ``laps_selected`` follows a change the user makes in the table by
        :data:`SELECTION_SETTLE_MS`; this cuts the wait short (when the
        workspace changes, before a saved selection is retried). :meth:`select_paths`
        calls it itself. Nothing is emitted when the selection is the one
        already announced.
        """
        self._selection_timer.stop()
        self._announce_selection()

    def is_indexing(self) -> bool:
        """``True`` while captures are being read in the background."""
        return self._index_stop is not None

    def is_pending(self, path: Path) -> bool:
        """A CSV without a schema line may not have a row yet."""
        return path in self._pending_files

    def wait_until_indexed(self, timeout_s: float = 30.0) -> bool:
        """Process events until the background reading is over (tests, scripts).

        Returns ``False`` if it is still going on after ``timeout_s``.
        """
        deadline = time.monotonic() + timeout_s
        while self.is_indexing():
            if time.monotonic() > deadline:
                return False
            QCoreApplication.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
            time.sleep(0.002)  # leave the processor (and the GIL) to the worker
        return True

    def shutdown(self) -> None:
        """Stop the background reading and wait for its thread. Idempotent."""
        self._index_closing.set()
        self._stop_indexing()
        self._index_pool.waitForDone(3000)
        self._index_tasks = 0
        self._gc_pause.release()

    # ------------------------------------------------------------------
    # Background reading
    # ------------------------------------------------------------------

    def _stop_indexing(self) -> None:
        if self._index_stop is not None:
            self._index_stop.set()
        self._index_stop = None
        self._pending_files.clear()

    def _start_indexing(self, pending: list[Path]) -> None:
        # A new listing supersedes the run in progress: what that one has
        # already read is in the index, the rest is asked for again here.
        self._stop_indexing()
        self._index_run += 1
        if not pending:
            return
        self._index_stop = threading.Event()
        self._pending_files.update(pending)
        self._index_tasks += 1
        self._gc_pause.hold()
        self._index_pool.start(
            _IndexTask(
                self._index_run,
                list(pending),
                self._index_signals,
                self._index_stop,
                self._index_closing,
            )
        )

    def _on_indexed(self, run_id: int, path: Path, info: CaptureInfo | None) -> None:
        self._gc_pause.collect_young()  # here, on the GUI thread
        if run_id != self._index_run:
            return  # a result of a listing that was replaced
        self._pending_files.discard(path)
        if info is None:
            self._model.remove(path)  # it was not a capture after all
        else:
            self._model.upsert(info)
        pinned = self._model.is_reference(path)
        if pinned:
            self._recheck_references(indexed=path)
        # Either the selected lap or its reference can finish indexing last.
        if self._announced and (pinned or self._announced[0] == path):
            self._signals.set_reference_lap(self._reference_in_force(self._announced))
        self._update_summary()

    def _on_index_finished(self, run_id: int) -> None:
        # Every task reports here once, also the ones a newer listing
        # replaced: the collector comes back when none is left running.
        self._index_tasks = max(self._index_tasks - 1, 0)
        if not self._index_tasks:
            self._gc_pause.release()
        if run_id != self._index_run:
            return
        self._pending_files.clear()
        self._index_stop = None
        self._update_summary()
        if not self._index_closing.is_set():
            self.indexing_finished.emit()

    def _update_summary(self) -> None:
        self._update_empty()
        text = tr("{n} captures").format(n=self._model.rowCount())
        if self._pending_files:
            text += " · " + tr("reading {n}…").format(n=len(self._pending_files))
        self._summary_button.setText(text)

    def _update_empty(self) -> None:
        self._update_controls()
        empty = self._proxy.rowCount() == 0
        self._empty.setVisible(empty)
        self._view.setVisible(not empty)
        if empty:
            self._empty.setText(
                tr("No laps match the filter.")
                if self._model.rowCount()
                else tr("No laps found. Open a folder with lap CSVs or start a capture.")
            )

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _toggle_current(self) -> None:
        index = self._view.currentIndex()
        if index.isValid():
            flags = QItemSelectionModel.SelectionFlag
            self._view.selectionModel().select(index, flags.Toggle | flags.Rows)

    def _update_controls(self) -> None:
        visible = self._proxy.rowCount()
        selected = len(self._ordered)
        self.selection_count_changed.emit(selected)
        self._select_visible.setText(
            tr("Select 1 visible") if visible == 1 else tr("Select {n} visible").format(n=visible)
        )
        self._select_visible.setEnabled(selected < visible)
        self._clear_selection.setEnabled(bool(selected))
        self._selection_count.setText(
            tr("1 selected") if selected == 1 else tr("{n} selected").format(n=selected)
        )

    def _on_selection_changed(self, *_args) -> None:
        # Qt can reorder ranges when sorting or deselecting a middle row.
        # Keep the first pick as reference, then append newly checked files.
        rows = self._view.selectionModel().selectedRows()
        current = dict.fromkeys(Path(index.data(self._model.PathRole)) for index in rows)
        kept = [path for path in self._ordered if path in current]
        for path in kept:
            del current[path]
        self._ordered = [*kept, *current]
        self._checks.viewport().update()
        self._update_controls()
        self._selection_timer.start()

    def _announce_selection(self) -> None:
        paths = self.selected_paths()
        if paths == self._announced:
            return
        self._announced = list(paths)
        # The reference in force goes first, quietly: the selection that
        # follows carries it to whoever compares laps.
        self._signals.set_reference_lap(self._reference_in_force(paths), announce=False)
        self._signals.laps_selected.emit(paths)

    # ------------------------------------------------------------------
    # The lap fixed as reference
    # ------------------------------------------------------------------

    @staticmethod
    def _reference_key(capture: CaptureInfo | None) -> str | None:
        """What a reference lap is fixed for: the car and the track of the lap."""
        if capture is None or not capture.car or not capture.track:
            return None
        return f"{capture.car}|{capture.track}"

    def _capture_of(self, path: Path) -> CaptureInfo | None:
        return self._model.capture_at(self._model.row_of(path))

    def _load_references(self) -> dict[str, Path]:
        raw = app_settings().value(SETTINGS_REFERENCE_LAPS, "")
        try:
            stored = json.loads(raw) if isinstance(raw, str) and raw else {}
        except ValueError:
            stored = {}
        if not isinstance(stored, dict):
            return {}
        return {str(key): Path(str(value)) for key, value in stored.items() if value}

    def _save_references(self) -> None:
        payload = {key: str(path) for key, path in sorted(self._references.items())}
        app_settings().setValue(SETTINGS_REFERENCE_LAPS, json.dumps(payload))
        self._model.set_reference_paths(list(self._references.values()))

    def _store_references(self) -> None:
        self._save_references()
        # The same selection may now have another reference in front.
        self._signals.set_reference_lap(self._reference_in_force(self._announced))

    def _recheck_references(self, *, indexed: Path | None = None) -> None:
        """A file rewritten in place can now belong to another car or track."""
        stale = []
        for key, path in self._references.items():
            if indexed is not None and path != indexed:
                continue
            capture = self._capture_of(path)
            # A missing row may be in another folder or awaiting inspection.
            # Only an explicit result from the indexer rules out a capture.
            if capture is None:
                if path == indexed:
                    stale.append(key)
            elif not capture.pending and (
                not capture.counts_as_lap or self._reference_key(capture) != key
            ):
                stale.append(key)
        if stale:
            for key in stale:
                del self._references[key]
            self._store_references()

    def reference_for(self, path: Path) -> Path | None:
        """The lap fixed as reference for the car and track of ``path``, if it is there."""
        key = self._reference_key(self._capture_of(Path(path)))
        fixed = self._references.get(key) if key is not None else None
        if fixed is None or self.is_pending(fixed):
            return None
        return fixed if fixed.is_file() else None

    def _reference_in_force(self, paths: list[Path]) -> Path | None:
        """The fixed reference that goes with a selection: that of its first lap."""
        return self.reference_for(paths[0]) if paths else None

    def can_be_reference(self, path: Path) -> bool:
        """A whole lap of a known car on a known track can be a reference."""
        capture = self._capture_of(Path(path))
        return (
            capture is not None
            and capture.counts_as_lap
            and self._reference_key(capture) is not None
        )

    def set_reference(self, path: Path) -> bool:
        """Fix ``path`` as the reference lap of its car and track. False if it cannot be."""
        path = Path(path)
        if not self.can_be_reference(path):
            return False
        key = self._reference_key(self._capture_of(path))
        assert key is not None
        self._references[key] = path
        self._store_references()
        return True

    def clear_reference(self, path: Path) -> None:
        """Forget the reference lap fixed for the car and track of ``path``."""
        # A pinned row may not have its car and track yet during a refresh.
        keys = [key for key, fixed in self._references.items() if fixed == path]
        if not keys:
            key = self._reference_key(self._capture_of(Path(path)))
            if key is not None and key in self._references:
                keys.append(key)
        if keys:
            for key in keys:
                del self._references[key]
            self._store_references()

    def _on_context_menu(self, pos) -> None:
        index = self._view.indexAt(pos)
        if not index.isValid():
            return
        path = self._model.path_at(self._proxy.mapToSource(index).row())
        if path is None:
            return
        menu = QMenu(self._view)
        if self._model.is_reference(path):
            menu.addAction(
                tr("Stop using it as the reference lap"), lambda: self.clear_reference(path)
            )
        else:
            action = menu.addAction(
                tr("Use as the reference lap"), lambda: self.set_reference(path)
            )
            action.setEnabled(self.can_be_reference(path))
            if not action.isEnabled():
                action.setToolTip(tr("Only a whole lap of a known car and track can be one."))
        folder = path.parent
        menu.addSeparator()
        menu.addAction(tr("Move to folder…"), lambda: self.folders_requested.emit())
        only = menu.addAction(tr("Show only its folder"), lambda: self.show_folder(folder))
        only.setEnabled(folder != self.workspace_root())
        menu.addAction(
            tr("Open its folder"),
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder))),
        )
        menu.setToolTipsVisible(True)
        menu.exec(self._view.viewport().mapToGlobal(pos))


__all__ = ["SELECTION_SETTLE_MS", "CapturesDock"]
