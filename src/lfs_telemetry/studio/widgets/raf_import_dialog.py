"""Import a RAF file without freezing the window (File > Import RAF...).

A lap written by LFS 0.8 has 1000 samples per second. Reading it is quick,
writing the CSV is not, and it used to happen inside the menu action, on
the GUI thread. :class:`RafImportJob` runs
:func:`lfs_telemetry.telemetry.raf.import_raf` on a pool thread, shows a
progress dialog with a Cancel button and tells the user how it ended.
"""

from __future__ import annotations

import contextlib
import logging
import threading
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QObject, QRunnable, Qt, QThreadPool, Signal, Slot
from PySide6.QtWidgets import QMessageBox, QProgressDialog, QWidget

from ...telemetry.raf import (
    STAGE_CONVERT,
    STAGE_READ,
    STAGE_WRITE,
    RafImportCancelled,
    RafImportResult,
    import_raf,
)
from ..i18n import tr

logger = logging.getLogger(__name__)


class _Signals(QObject):
    """Lives in the GUI thread; the worker's emissions are queued to it."""

    progress = Signal(float, str)
    finished = Signal(object)  # RafImportResult
    failed = Signal(str)
    cancelled = Signal()


class _ImportTask(QRunnable):
    """The import itself, on a thread of the pool."""

    def __init__(
        self,
        raf_path: Path,
        out_dir: Path,
        signals: _Signals,
        cancel: threading.Event,
    ) -> None:
        super().__init__()
        self.setAutoDelete(True)
        self._raf_path = raf_path
        self._out_dir = out_dir
        self._signals = signals
        self._cancel = cancel

    def _emit(self, signal, *args) -> None:
        # The receiver is gone when the window was closed meanwhile.
        with contextlib.suppress(RuntimeError):
            signal.emit(*args)

    @Slot()
    def run(self) -> None:
        try:
            result = import_raf(
                self._raf_path,
                self._out_dir,
                progress=lambda fraction, stage: self._emit(
                    self._signals.progress, fraction, stage
                ),
                cancelled=self._cancel.is_set,
            )
        except RafImportCancelled:
            self._emit(self._signals.cancelled)
        except Exception as exc:  # anything else is shown to the user
            logger.exception("RAF import of %s failed", self._raf_path)
            self._emit(self._signals.failed, str(exc))
        else:
            self._emit(self._signals.finished, result)


class RafImportJob(QObject):
    """One import: worker thread, progress dialog and the closing message.

    ``start()`` returns at once; the window stays responsive while the
    file is converted. ``imported`` carries the lap files written (before
    the closing message is shown) and ``done`` is emitted when the job is
    over, however it ended.
    """

    imported = Signal(list)  # list[Path]
    done = Signal()

    def __init__(self, raf_path: Path, out_dir: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._raf_path = Path(raf_path)
        self._out_dir = Path(out_dir)
        self._window = parent
        self._cancel = threading.Event()
        self._running = False
        self._signals = _Signals(self)
        self._signals.progress.connect(self._on_progress)
        self._signals.finished.connect(self._on_finished)
        self._signals.failed.connect(self._on_failed)
        self._signals.cancelled.connect(self._on_cancelled)
        self._dialog: QProgressDialog | None = None

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    @property
    def running(self) -> bool:
        return self._running

    def start(self) -> None:
        """Start the import in the background and show its progress."""
        if self._running:
            return
        self._running = True
        dialog = QProgressDialog(
            tr("Importing {0}…").format(self._raf_path.name),
            tr("Cancel"),
            0,
            100,
            self._window,
        )
        dialog.setWindowTitle(tr("Import RAF"))
        dialog.setWindowModality(Qt.WindowModality.WindowModal)
        # A lap at 100 Hz is done in half a second: no dialog for that.
        dialog.setMinimumDuration(400)
        dialog.setAutoClose(False)
        dialog.setAutoReset(False)
        dialog.canceled.connect(self.cancel)
        dialog.setValue(0)
        self._dialog = dialog
        app = QCoreApplication.instance()
        if app is not None:
            # Quitting with an import under way: stop it, the pool waits.
            app.aboutToQuit.connect(self.cancel)
        QThreadPool.globalInstance().start(
            _ImportTask(self._raf_path, self._out_dir, self._signals, self._cancel)
        )

    def cancel(self) -> None:
        """Ask the import to stop; it does at its next slice of the file."""
        self._cancel.set()

    # ------------------------------------------------------------------
    # Worker results (GUI thread)
    # ------------------------------------------------------------------

    def _on_progress(self, fraction: float, stage: str) -> None:
        dialog = self._dialog
        if dialog is None:
            return
        label = {
            STAGE_READ: tr("Reading {0}…"),
            STAGE_CONVERT: tr("Converting {0}…"),
            STAGE_WRITE: tr("Writing the lap of {0}…"),
        }.get(stage)
        if label is not None:
            dialog.setLabelText(label.format(self._raf_path.name))
        dialog.setValue(min(99, round(fraction * 100)))

    def _close_dialog(self) -> None:
        self._running = False
        dialog, self._dialog = self._dialog, None
        if dialog is not None:
            # Closing the dialog must not look like the user cancelling.
            with contextlib.suppress(RuntimeError, TypeError):
                dialog.canceled.disconnect(self.cancel)
            dialog.close()
            dialog.deleteLater()
        app = QCoreApplication.instance()
        if app is not None:
            with contextlib.suppress(RuntimeError, TypeError):
                app.aboutToQuit.disconnect(self.cancel)

    def _finish(self) -> None:
        self.done.emit()
        self.deleteLater()

    def _on_finished(self, result: RafImportResult) -> None:
        self._close_dialog()
        if not result.paths:
            QMessageBox.information(
                self._window,
                tr("Import RAF"),
                tr("No full lap recovered from this RAF."),
            )
            self._finish()
            return
        self.imported.emit(list(result.paths))
        text = tr("Imported {0} lap(s) into {1}.").format(len(result.paths), self._out_dir)
        if result.warnings:
            text += "\n\n" + "\n".join(result.warnings)
        QMessageBox.information(self._window, tr("Import RAF"), text)
        self._finish()

    def _on_failed(self, message: str) -> None:
        self._close_dialog()
        QMessageBox.warning(
            self._window,
            tr("Import RAF"),
            tr("Failed to read RAF: {0}").format(message),
        )
        self._finish()

    def _on_cancelled(self) -> None:
        self._close_dialog()
        self._finish()


__all__ = ["RafImportJob"]
