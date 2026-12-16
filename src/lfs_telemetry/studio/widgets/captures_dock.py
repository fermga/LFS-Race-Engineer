"""Captures dock: searchable, sortable, multi-selectable list of captures.

Listing the workspace never reads a capture on the GUI thread. A refresh
asks the catalog what it already knows (its index and the preamble of
new files, see :mod:`lfs_telemetry.telemetry.catalog`) and shows that at
once; captures that still have to be read get a placeholder row and are
read by a worker thread, which fills the rows in as it goes and leaves
the result in the index for the next time.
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
from ..workspace_state import WorkspaceState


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

    def run(self) -> None:  # type: ignore[override]
        def report(path: Path, info: CaptureInfo | None) -> None:
            self._emit(self._signals.indexed, self._run_id, path, info)

        def should_stop() -> bool:
            return self._stop.is_set() or self._closing.is_set()

        try:
            index_captures(self._paths, on_result=report, should_stop=should_stop)
        finally:
            self._emit(self._signals.finished, self._run_id)


class CapturesDock(QWidget):
    """Workspace browser. Multi-select → ``signals.laps_selected``."""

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

        self._view = QTableView(self)
        self._view.setModel(self._proxy)
        self._view.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self._view.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._view.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._view.setSortingEnabled(True)
        self._view.setAlternatingRowColors(True)
        self._view.setShowGrid(False)
        self._view.verticalHeader().setVisible(False)
        self._view.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self._view.horizontalHeader().setStretchLastSection(False)
        self._view.horizontalHeader().setDefaultAlignment(
            Qt.AlignLeft | Qt.AlignVCenter,
        )
        self._view.selectionModel().selectionChanged.connect(self._emit_selection)

        # Search box.
        self._search = QLineEdit(self)
        self._search.setPlaceholderText(tr("Filter (file, car, track)…"))
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self._proxy.setFilterFixedString)

        # Toolbar (refresh + counter).
        self._toolbar = QToolBar(self)
        refresh_action = QAction(tr("Refresh"), self)
        refresh_action.triggered.connect(self.refresh)
        refresh_action.setShortcut("F5")
        self._toolbar.addAction(refresh_action)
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
        self._columns_sized = False
        app = QCoreApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self.shutdown)
        # No reference to ``self`` here: this runs while it is being destroyed.
        self.destroyed.connect(lambda *_, closing=self._index_closing: closing.set())

        self.refresh()

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def refresh(self) -> None:
        """List the workspace again, keeping the rows of files that are still there."""
        scan = self._workspace.scan()
        self._model.sync(scan.captures)
        self._start_indexing(scan.pending)
        self._update_summary()
        self._signals.captures_refreshed.emit()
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
        """Select the rows of *paths* (and scroll to the first); return how many."""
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
        return count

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
        return True

    def shutdown(self) -> None:
        """Stop the background reading and wait for its thread. Idempotent."""
        self._index_closing.set()
        self._stop_indexing()
        self._index_pool.waitForDone(3000)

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
        if run_id != self._index_run:
            return  # a result of a listing that was replaced
        self._index_left = max(self._index_left - 1, 0)
        if info is None:
            self._model.remove(path)  # it was not a capture after all
        else:
            self._model.upsert(info)
        self._update_summary()

    def _on_index_finished(self, run_id: int) -> None:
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

    def _emit_selection(self, *_args) -> None:
        self._signals.laps_selected.emit(self.selected_paths())


__all__ = ["CapturesDock"]
