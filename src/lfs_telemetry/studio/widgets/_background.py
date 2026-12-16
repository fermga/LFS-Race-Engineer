"""Run a computation off the GUI thread and get its result back on it.

The map dock decodes the picture of an environment this way and the
elevation dock computes what a mesh shows along a track: work of tens of
milliseconds to a couple of seconds that used to freeze the window.

A widget owns one :class:`BackgroundJobs`. ``submit`` hands a function to
a worker thread; when it returns, the callback given with it runs on the
GUI thread with the result (or with the exception it raised). The
function must not touch widgets or any other object of the GUI thread:
plain data in, plain data out (a ``QImage`` is data, a ``QPixmap`` is
not).

``shutdown`` is part of closing the window: queued work is dropped, work
in progress is waited for briefly, and nothing is delivered afterwards.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Hashable
from typing import Any

from PySide6.QtCore import QCoreApplication, QObject, QRunnable, QThreadPool, Signal, Slot

_LOG = logging.getLogger(__name__)

#: Called on the GUI thread with ``(result, error)``; exactly one is not None
#: unless the function returned ``None`` without failing.
DoneCallback = Callable[[Any, BaseException | None], None]


class _Outbox(QObject):
    """Carries results from the worker threads to the GUI thread."""

    finished = Signal(int, object, object)  # job number, result, error


class _Task(QRunnable):
    def __init__(self, number: int, work: Callable[[], Any], outbox: _Outbox) -> None:
        super().__init__()
        self.setAutoDelete(True)
        self._number = number
        self._work = work
        # A strong reference: the outbox must outlive the widget that
        # started the task, because the task reports to it when it ends.
        self._outbox = outbox

    @Slot()
    def run(self) -> None:
        result: Any = None
        error: BaseException | None = None
        try:
            result = self._work()
        except Exception as exc:  # reported to the callback, never lost
            error = exc
        try:
            self._outbox.finished.emit(self._number, result, error)
        except RuntimeError:
            # The application is going away and took the outbox with it.
            _LOG.debug("background result dropped: the receiver is gone")


class BackgroundJobs(QObject):
    """The off-thread work of one widget.

    Jobs are identified by a ``key``: submitting a key that is already
    running does not start it twice, it only adds the callback. One
    worker thread runs them in order, so a widget never has more than
    one computation going.
    """

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(1)
        self._outbox = _Outbox()
        self._outbox.finished.connect(self._on_finished)
        self._next_number = 0
        self._callbacks: dict[int, list[DoneCallback]] = {}
        self._numbers: dict[Hashable, int] = {}
        self._closed = False

    # ------------------------------------------------------------------

    def submit(self, key: Hashable, work: Callable[[], Any], done: DoneCallback) -> bool:
        """Run ``work()`` on the worker thread, then ``done(result, error)`` here.

        Returns ``False`` when nothing was started: the same ``key`` is
        already running (``done`` is added to it) or :meth:`shutdown` was
        called (``done`` is never called).
        """
        if self._closed:
            return False
        number = self._numbers.get(key)
        if number is not None:
            self._callbacks[number].append(done)
            return False
        number = self._next_number
        self._next_number += 1
        self._numbers[key] = number
        self._callbacks[number] = [done]
        self._pool.start(_Task(number, work, self._outbox))
        return True

    def is_running(self, key: Hashable) -> bool:
        return key in self._numbers

    @property
    def closed(self) -> bool:
        """:meth:`shutdown` was called: nothing is started or delivered any more."""
        return self._closed

    @property
    def pending(self) -> int:
        """Jobs submitted whose result has not been delivered yet."""
        return len(self._callbacks)

    def wait(self, timeout_ms: int = 30_000) -> bool:
        """Block until every job has been delivered (tests, benchmarks).

        Runs the callbacks, so it must be called from the GUI thread.
        Returns ``False`` if the time ran out.
        """
        remaining = int(timeout_ms)
        while self._callbacks and not self._closed:
            step = min(remaining, 50)
            self._pool.waitForDone(step)
            # Deliver what the workers posted (a queued signal).
            QCoreApplication.sendPostedEvents(self)
            QCoreApplication.processEvents()
            remaining -= step
            if remaining <= 0:
                break
        return not self._callbacks

    def shutdown(self, wait_ms: int = 2000) -> None:
        """Drop queued work, wait briefly for the rest, deliver nothing more.

        Safe to call more than once.
        """
        self._closed = True
        self._pool.clear()
        self._pool.waitForDone(int(wait_ms))
        self._callbacks.clear()
        self._numbers.clear()

    # ------------------------------------------------------------------

    @Slot(int, object, object)
    def _on_finished(self, number: int, result: object, error: object) -> None:
        callbacks = self._callbacks.pop(number, None)
        for key in [k for k, n in self._numbers.items() if n == number]:
            del self._numbers[key]
        if callbacks is None or self._closed:
            return
        for done in callbacks:
            try:
                done(result, error if isinstance(error, BaseException) else None)
            except Exception:
                # One widget's callback must not take the event loop down.
                _LOG.exception("background job callback failed")


__all__ = ["BackgroundJobs", "DoneCallback"]
