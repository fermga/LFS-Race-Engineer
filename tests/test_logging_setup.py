"""Uncaught errors end up in the log file (MEJ-14)."""

from __future__ import annotations

import logging
import sys
import threading

import pytest

from lfs_telemetry import logging_setup


@pytest.fixture
def restore_hooks():
    saved = (sys.excepthook, threading.excepthook, list(logging.getLogger().handlers))
    yield
    sys.excepthook, threading.excepthook = saved[0], saved[1]
    root = logging.getLogger()
    for handler in list(root.handlers):
        if handler not in saved[2]:
            root.removeHandler(handler)
            handler.close()


def _flush() -> None:
    for handler in logging.getLogger().handlers:
        handler.flush()


def test_log_file_lives_in_the_user_data_folder(restore_hooks):
    from lfs_telemetry import user_dirs

    path = logging_setup.configure_logging("studio")
    logging.getLogger("lfs_telemetry.test").warning("hello %s", "log")
    _flush()

    assert path == user_dirs.logs_dir() / "studio.log"
    assert "hello log" in path.read_text(encoding="utf-8")
    assert logging_setup.current_log_file() == path


def test_uncaught_exception_is_logged_with_its_traceback(restore_hooks):
    seen: list[str] = []
    path = logging_setup.configure_logging(
        "studio", on_uncaught=lambda t, e, p: seen.append(f"{t.__name__}:{e}")
    )

    try:
        raise ValueError("boom in a slot")
    except ValueError:
        sys.excepthook(*sys.exc_info())
    _flush()

    text = path.read_text(encoding="utf-8")
    assert "uncaught exception in the main thread" in text
    assert "ValueError: boom in a slot" in text
    assert "Traceback" in text
    assert seen == ["ValueError:boom in a slot"]


def test_uncaught_exception_in_a_thread_is_logged(restore_hooks):
    path = logging_setup.configure_logging("studio")

    def work() -> None:
        raise RuntimeError("worker died")

    t = threading.Thread(target=work, name="lap-loader")
    t.start()
    t.join()
    _flush()

    text = path.read_text(encoding="utf-8")
    assert "uncaught exception in thread lap-loader" in text
    assert "RuntimeError: worker died" in text


def test_a_failing_error_callback_does_not_propagate(restore_hooks):
    def bad_callback(*_a) -> None:
        raise OSError("dialog failed")

    logging_setup.configure_logging("studio", on_uncaught=bad_callback)
    try:
        raise KeyError("x")
    except KeyError:
        sys.excepthook(*sys.exc_info())  # must not raise


def test_exception_in_a_qt_slot_is_logged_and_the_app_survives(restore_hooks):
    pytest.importorskip("PySide6")
    pytest.importorskip("pyqtgraph")
    from PySide6.QtCore import QEventLoop, QObject, QTimer, Signal

    from lfs_telemetry.studio.app import create_app

    path = logging_setup.configure_logging("studio")
    create_app([sys.argv[0]])  # the same QApplication every Studio test shares

    class Emitter(QObject):
        fired = Signal()

    def slot() -> None:
        raise ZeroDivisionError("slot failed")

    emitter = Emitter()
    emitter.fired.connect(slot)
    after: list[bool] = []
    loop = QEventLoop()

    def later() -> None:
        after.append(True)
        loop.quit()

    QTimer.singleShot(0, emitter.fired.emit)
    QTimer.singleShot(50, later)
    QTimer.singleShot(5000, loop.quit)  # safety net: never hang the suite
    loop.exec()
    _flush()

    assert after == [True], "the event loop kept running after the failing slot"
    assert "ZeroDivisionError: slot failed" in path.read_text(encoding="utf-8")
