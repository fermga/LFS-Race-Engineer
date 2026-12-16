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

import threading
import time
from pathlib import Path

from PySide6.QtCore import (
    QCoreApplication,
    QEventLoop,
    QObject,
    QRunnable,
    QSortFilterProxyModel,
    Qt,
    QThreadPool,
    QTimer,
    Signal,
)
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QPushButton,
    QTableView,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from ...telemetry.catalog import CaptureInfo, index_captures
from ..i18n import tr
from ..models import CapturesTableModel
from ..signals import SignalBus
from ..worker_gc import GcPause
from ..workspace_state import WorkspaceState

#: How long a selection the user is making must stay unchanged before
#: ``laps_selected`` is emitted (milliseconds). A selection made by code
#: (:meth:`CapturesDock.select_paths`) is announced at once.
SELECTION_SETTLE_MS = 100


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
        self._view.verticalHeader().setVisible(False)
        self._view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._view.horizontalHeader().setStretchLastSection(False)
        self._view.horizontalHeader().setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        )
        # The user's selection changes are announced once they settle:
        # dragging over ten rows is one selection, not ten.
        self._announced: list[Path] = []
        self._selection_timer = QTimer(self)
        self._selection_timer.setSingleShot(True)
        self._selection_timer.setInterval(SELECTION_SETTLE_MS)
        self._selection_timer.timeout.connect(self._announce_selection)
        self._view.selectionModel().selectionChanged.connect(self._on_selection_changed)

        # Search box.
        self._search = QLineEdit(self)
        self._search.setPlaceholderText(tr("Filter (file, car, track)…"))
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self._proxy.setFilterFixedString)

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

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)
        layout.addLayout(bar)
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
        self._index_left = 0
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

        The table is updated in place, so the selection (which is by
        file) survives: pressing F5, or a lap arriving during a capture,
        does not deselect anything nor reload the laps on screen. When
        the workspace is another folder, the laps of the previous one are
        gone from the list, and that is announced at once.
        """
        root = Path(self._workspace.workspace)
        moved = self._listed_root is not None and root != self._listed_root
        self._listed_root = root
        scan = self._workspace.scan()
        self._model.sync(scan.captures)
        self._start_indexing(scan.pending)
        self._update_summary()
        self._signals.captures_refreshed.emit()
        if moved:
            self.flush_selection()
        if not self._columns_sized and self._model.rowCount():
            # Once: after that the widths are the user's.
            self._view.resizeColumnsToContents()
            self._columns_sized = True

    def selected_paths(self) -> list[Path]:
        rows = self._view.selectionModel().selectedRows()
        out: list[Path] = []
        for proxy_idx in rows:
            src_row = self._proxy.mapToSource(proxy_idx).row()
            p = self._model.path_at(src_row)
            if p is not None:
                out.append(p)
        return out

    def select_paths(self, paths: list[Path]) -> int:
        """Select the rows of *paths* (and scroll to the first); return how many.

        A selection made by code is one change, not a drag: it is
        announced before this returns (``laps_selected``, unless the
        selection is the one already announced), so the caller can go on
        to use the laps and whoever listens has them at once.
        """
        from PySide6.QtCore import QItemSelection, QItemSelectionModel

        wanted = {Path(p).resolve() for p in paths}
        selection = QItemSelection()
        first = None
        count = 0
        for row in range(self._model.rowCount()):
            path = self._model.path_at(row)
            if path is None or Path(path).resolve() not in wanted:
                continue
            proxy_idx = self._proxy.mapFromSource(self._model.index(row, 0))
            if not proxy_idx.isValid():
                continue
            selection.select(proxy_idx, proxy_idx)
            first = first or proxy_idx
            count += 1
        flags = (
            QItemSelectionModel.SelectionFlag.ClearAndSelect
            | QItemSelectionModel.SelectionFlag.Rows
        )
        self._view.selectionModel().select(selection, flags)
        if first is not None:
            self._view.scrollTo(first)
        self.flush_selection()
        return count

    def flush_selection(self) -> None:
        """Announce the current selection now, without waiting for it to settle.

        ``laps_selected`` follows a change the user makes in the table by
        :data:`SELECTION_SETTLE_MS`; this cuts the wait short (when the
        window closes, when the workspace changes). :meth:`select_paths`
        calls it itself. Nothing is emitted when the selection is the one
        already announced.
        """
        self._selection_timer.stop()
        self._announce_selection()

    def is_indexing(self) -> bool:
        """``True`` while captures are being read in the background."""
        return self._index_left > 0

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
        self._index_left = 0

    def _start_indexing(self, pending: list[Path]) -> None:
        # A new listing supersedes the run in progress: what that one has
        # already read is in the index, the rest is asked for again here.
        self._stop_indexing()
        self._index_run += 1
        if not pending:
            return
        self._index_stop = threading.Event()
        self._index_left = len(pending)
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
        self._index_left = max(self._index_left - 1, 0)
        if info is None:
            self._model.remove(path)  # it was not a capture after all
        else:
            self._model.upsert(info)
        self._update_summary()

    def _on_index_finished(self, run_id: int) -> None:
        # Every task reports here once, also the ones a newer listing
        # replaced: the collector comes back when none is left running.
        self._index_tasks = max(self._index_tasks - 1, 0)
        if not self._index_tasks:
            self._gc_pause.release()
        if run_id != self._index_run:
            return
        self._index_left = 0
        self._index_stop = None
        self._update_summary()

    def _update_summary(self) -> None:
        text = tr("{n} captures").format(n=self._model.rowCount())
        if self._index_left:
            text += " · " + tr("reading {n}…").format(n=self._index_left)
        self._summary_button.setText(text)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _on_selection_changed(self, *_args) -> None:
        self._selection_timer.start()  # restarts the wait if it was running

    def _announce_selection(self) -> None:
        paths = self.selected_paths()
        if paths == self._announced:
            return
        self._announced = list(paths)
        self._signals.laps_selected.emit(paths)


__all__ = ["SELECTION_SETTLE_MS", "CapturesDock"]
