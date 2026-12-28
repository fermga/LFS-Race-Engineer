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


def test_an_exception_that_repeats_is_written_once_and_then_counted(restore_hooks):
    """A slot that fails 30 times a second filled the five files of the log in two minutes."""
    path = logging_setup.configure_logging("studio")

    def fail(what: str) -> None:
        try:
            raise ValueError(what)
        except ValueError:
            sys.excepthook(*sys.exc_info())

    for _ in range(120):
        fail("the same")
    fail("another")
    _flush()

    text = path.read_text(encoding="utf-8")
    assert text.count("Traceback") == 2
    assert text.count("the same exception in the main thread") == 2
    assert "10 times now: ValueError: the same" in text
    assert "100 times now: ValueError: the same" in text


def test_the_count_of_errors_does_not_grow_without_end(restore_hooks, monkeypatch):
    monkeypatch.setattr(logging_setup, "_ERRORS_COUNTED", 5)
    path = logging_setup.configure_logging("studio")
    for n in range(20):
        try:
            raise ValueError(f"reading {n}")
        except ValueError:
            sys.excepthook(*sys.exc_info())
    _flush()

    assert path.read_text(encoding="utf-8").count("Traceback") == 20


def test_an_exception_of_another_thread_that_comes_by_sys_excepthook_names_it(restore_hooks):
    """The threads of the pool of Qt report there, and were taken for the main one."""
    path = logging_setup.configure_logging("studio")

    def work() -> None:
        try:
            raise RuntimeError("pool job")
        except RuntimeError:
            sys.excepthook(*sys.exc_info())

    t = threading.Thread(target=work, name="pool-3")
    t.start()
    t.join()
    _flush()

    text = path.read_text(encoding="utf-8")
    assert "uncaught exception in thread pool-3" in text and "main thread" not in text
