"""The notice of an error that nobody caught.

:mod:`lfs_telemetry.logging_setup` writes such an error to the log and hands
it over from the thread where it happened, which can be any: Studio listens to
LFS, serves pages and loads laps in threads of its own. Qt only allows windows
in one of them. And an error in something that runs many times a second comes
back as soon as its notice is closed or, in what arrives from another thread,
while it is still open, since a modal dialog keeps the events going.

So the notice is always given on the thread of the interface, each error once,
and one dialog at a time: what fails while one is open is told when it closes.
"""

from __future__ import annotations

import threading
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QThread, Signal, Slot
from PySide6.QtWidgets import QMessageBox

from ..logging_setup import raised_at
from .i18n import tr

#: Characters of an error that a dialog has room for. The log has it whole.
_LONGEST = 300


class ErrorReporter(QObject):
    """Create it on the thread of the interface; :meth:`report` may be called from any."""

    _arrived = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._interface = threading.get_ident()
        self._lock = threading.Lock()
        self._told: set[tuple[str, str, int]] = set()
        self._waiting: list[str] = []
        self._log: Path | None = None
        self._open = False
        # Queued also from this thread: an error raised while a window is
        # being painted must not open another on top of it.
        self._arrived.connect(self._show, Qt.ConnectionType.QueuedConnection)

    def report(self, exc_type: type[BaseException], exc: BaseException, log_path: Path) -> None:
        """Tell the user of an error that was not caught, unless it is one already told."""
        key = (exc_type.__name__, *raised_at(exc.__traceback__))
        said = f"{exc_type.__name__}: {exc}"
        with self._lock:
            if key in self._told:
                return
            self._told.add(key)
            self._waiting.append(said if len(said) <= _LONGEST else said[:_LONGEST] + "…")
            self._log = log_path
        if threading.get_ident() == self._interface and not QThread.currentThread().loopLevel():
            self._show()  # no event loop runs: there is no later
        else:
            self._arrived.emit()

    @Slot()
    def _show(self) -> None:
        with self._lock:
            if self._open or not self._waiting:
                return
            errors, self._waiting = self._waiting, []
            self._open = True
        try:
            QMessageBox.critical(
                None,
                tr("Unexpected error"),
                tr(
                    "Something went wrong: {error}\n\n"
                    "The application will keep running. Details were written to:\n{path}"
                ).format(error="\n".join(errors), path=self._log),
            )
        finally:
            self._open = False
        if self._waiting:
            self._arrived.emit()
