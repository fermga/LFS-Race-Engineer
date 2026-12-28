"""The notice of an error nobody caught: on the thread of the interface, once, one at a time."""

from __future__ import annotations

import sys
import threading

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QEventLoop, QRunnable, QThreadPool, QTimer
from PySide6.QtWidgets import QMessageBox

from lfs_telemetry import logging_setup
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.error_report import ErrorReporter


class _Dialogs:
    """Stands in for ``QMessageBox.critical``: what it said, where, and how many were open at once."""

    def __init__(self) -> None:
        self.texts: list[str] = []
        self.threads: set[int] = set()
        self.most_open = 0
        self._open = 0
        self.stays_ms = 0

    def __call__(self, _parent, _title: str, text: str) -> None:
        self.texts.append(text)
        self.threads.add(threading.get_ident())
        self._open += 1
        self.most_open = max(self.most_open, self._open)
        if self.stays_ms:
            _run(self.stays_ms)  # a modal dialog keeps the events going
        self._open -= 1


def _run(ms: int) -> None:
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


@pytest.fixture
def dialogs(monkeypatch):
    create_app([sys.argv[0]])
    shown = _Dialogs()
    monkeypatch.setattr(QMessageBox, "critical", shown)
    hooks = sys.excepthook, threading.excepthook
    reporter = ErrorReporter()
    logging_setup.configure_logging("studio", on_uncaught=reporter.report)
    yield shown
    sys.excepthook, threading.excepthook = hooks


def _fails(message: str = "worker died") -> None:
    raise RuntimeError(message)


def test_an_error_in_another_thread_is_told_on_the_thread_of_the_interface(dialogs):
    """The dialog was built, with an event loop of its own, in the thread that failed."""
    worker = threading.Thread(target=_fails, name="observer-laps")
    worker.start()
    worker.join()
    assert dialogs.texts == [], "nothing is shown from the thread that failed"

    _run(50)

    assert len(dialogs.texts) == 1 and "RuntimeError: worker died" in dialogs.texts[0]
    assert dialogs.threads == {threading.get_ident()}


def test_an_error_in_a_thread_of_the_pool_too(dialogs):
    class Job(QRunnable):
        def run(self) -> None:
            _fails("job died")

    pool = QThreadPool()
    pool.start(Job())
    assert pool.waitForDone(5000)
    _run(50)

    assert len(dialogs.texts) == 1 and "job died" in dialogs.texts[0]
    assert dialogs.threads == {threading.get_ident()}


def test_an_error_that_repeats_is_told_once_and_never_on_top_of_itself(dialogs):
    """It came back as soon as its dialog was closed, or opened one more on top of it."""
    dialogs.stays_ms = 60
    timer = QTimer()
    timer.timeout.connect(_fails)
    timer.start(5)
    for delay in range(0, 50, 10):  # like what arrives from another thread
        QTimer.singleShot(delay, _fails)
    _run(250)
    timer.stop()

    assert len(dialogs.texts) == 1 and dialogs.most_open == 1


def test_other_errors_wait_for_the_dialog_to_be_closed_and_come_together(dialogs):
    dialogs.stays_ms = 60

    def other() -> None:
        raise KeyError("another")

    def third() -> None:
        raise OSError("a third")

    for delay, failure in ((0, _fails), (20, other), (30, third)):
        QTimer.singleShot(delay, failure)
    _run(250)

    assert dialogs.most_open == 1 and len(dialogs.texts) == 2
    assert "worker died" in dialogs.texts[0]
    assert "KeyError: 'another'" in dialogs.texts[1] and "OSError: a third" in dialogs.texts[1]


def test_without_an_event_loop_the_error_is_told_at_once(dialogs):
    """An error that ends the start of the program: there is no later."""
    try:
        _fails("no window yet")
    except RuntimeError:
        sys.excepthook(*sys.exc_info())

    assert len(dialogs.texts) == 1 and "no window yet" in dialogs.texts[0]


def test_a_very_long_message_is_cut_short(dialogs):
    try:
        _fails("x" * 5000)
    except RuntimeError:
        sys.excepthook(*sys.exc_info())

    assert len(dialogs.texts[0]) < 1000 and "…" in dialogs.texts[0]
    assert str(logging_setup.current_log_file()) in dialogs.texts[0]
