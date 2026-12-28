"""Logging and last-resort error reporting for the application.

The packaged Studio is a windowed program: it has no console, so an
exception raised inside a Qt slot, a worker thread or a hard crash used
to vanish without a trace. :func:`configure_logging` gives every run a
rotating log file in the user data folder and routes there:

* everything logged through :mod:`logging`;
* uncaught exceptions of the main thread (``sys.excepthook``, which is
  also where PySide6 delivers exceptions raised in slots);
* uncaught exceptions of other threads (``threading.excepthook``, and
  ``sys.excepthook`` for the threads that Qt starts);
* interpreter crashes (``faulthandler``);
* Qt's own warnings and errors (installed by the Studio launcher with
  :func:`install_qt_message_handler`).

This module is Qt-free except for that last function.
"""

from __future__ import annotations

import faulthandler
import logging
import logging.handlers
import sys
import threading
from collections.abc import Callable
from pathlib import Path
from types import TracebackType

from . import user_dirs

logger = logging.getLogger(__name__)

LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"
_MAX_BYTES = 1_000_000
_BACKUPS = 4
_ERRORS_COUNTED = 200

_configured_path: Path | None = None
_fault_file = None  # kept open for faulthandler

ExceptionCallback = Callable[[type[BaseException], BaseException, Path], None]


def raised_at(tb: TracebackType | None) -> tuple[str, int]:
    """The file and line where the exception of ``tb`` was raised."""
    if tb is None:
        return "", 0
    while tb.tb_next is not None:
        tb = tb.tb_next
    return tb.tb_frame.f_code.co_filename, tb.tb_lineno


def log_file_path(name: str = "studio") -> Path:
    """Path of the log file for *name* (``studio``, ``capture``...)."""
    return user_dirs.logs_dir() / f"{name}.log"


def configure_logging(
    name: str = "studio",
    *,
    level: int = logging.INFO,
    on_uncaught: ExceptionCallback | None = None,
) -> Path:
    """Send logs and uncaught errors to a rotating file; return its path.

    Safe to call more than once: later calls replace the handlers
    installed by earlier ones. *on_uncaught* is called after an uncaught
    exception has been logged (the Studio uses it to show a dialog), on
    the thread where it happened; it must not raise.

    An exception that repeats, as one in a timer does many times a second,
    is written whole the first time and counted from then on (a line at 10,
    100, 1000...): the log is kept short, and a flood of one error would
    push out everything that led to it.
    """
    global _configured_path, _fault_file

    path = log_file_path(name)
    root = logging.getLogger()
    for handler in list(root.handlers):
        if getattr(handler, "_lfs_re_handler", False):
            root.removeHandler(handler)
            handler.close()
    file_handler = logging.handlers.RotatingFileHandler(
        path, maxBytes=_MAX_BYTES, backupCount=_BACKUPS, encoding="utf-8", delay=True
    )
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    file_handler._lfs_re_handler = True  # type: ignore[attr-defined]
    root.addHandler(file_handler)
    root.setLevel(min(root.level or level, level) if root.level else level)

    seen: dict[tuple[str, str, int], int] = {}

    def _report(
        exc_type: type[BaseException],
        exc: BaseException,
        tb: TracebackType | None,
        where: str,
    ) -> None:
        if issubclass(exc_type, KeyboardInterrupt):
            return
        uncaught = logging.getLogger("lfs_telemetry.uncaught")
        said = f"{exc_type.__name__}: {exc}"
        key = said, *raised_at(tb)
        times = seen[key] = seen.get(key, 0) + 1
        if times == 1:
            if len(seen) > _ERRORS_COUNTED:  # their text changes each time
                seen.clear()
            uncaught.critical("uncaught exception in %s", where, exc_info=(exc_type, exc, tb))
        elif str(times).strip("0") == "1":
            uncaught.critical("the same exception in %s, %d times now: %s", where, times, said)
        if on_uncaught is not None:
            try:
                on_uncaught(exc_type, exc, path)
            except Exception:  # the reporter itself must never take the app down
                logger.exception("error callback failed")

    def _sys_hook(
        exc_type: type[BaseException], exc: BaseException, tb: TracebackType | None
    ) -> None:
        # A job of the thread pool of Qt that raises comes here as well.
        thread = threading.current_thread()
        main = thread is threading.main_thread()
        _report(exc_type, exc, tb, "the main thread" if main else f"thread {thread.name}")

    def _thread_hook(args: threading.ExceptHookArgs) -> None:
        if args.exc_value is None:
            return
        thread_name = args.thread.name if args.thread else "?"
        _report(args.exc_type, args.exc_value, args.exc_traceback, f"thread {thread_name}")

    sys.excepthook = _sys_hook
    threading.excepthook = _thread_hook

    # Hard crashes (segfaults in native code) cannot be caught: faulthandler
    # at least leaves the Python stacks of every thread in a file.
    try:
        if _fault_file is not None:
            _fault_file.close()
        _fault_file = open(path.with_name(f"{name}-crash.log"), "a", encoding="utf-8")  # noqa: SIM115
        faulthandler.enable(file=_fault_file, all_threads=True)
    except (OSError, RuntimeError, ValueError):
        _fault_file = None

    _configured_path = path
    return path


def current_log_file() -> Path | None:
    """The file chosen by the last :func:`configure_logging` call, if any."""
    return _configured_path


def install_qt_message_handler() -> None:
    """Route Qt's debug/warning/critical messages into :mod:`logging`."""
    from PySide6.QtCore import QtMsgType, qInstallMessageHandler

    qt_logger = logging.getLogger("qt")
    levels = {
        QtMsgType.QtDebugMsg: logging.DEBUG,
        QtMsgType.QtInfoMsg: logging.INFO,
        QtMsgType.QtWarningMsg: logging.WARNING,
        QtMsgType.QtCriticalMsg: logging.ERROR,
        QtMsgType.QtFatalMsg: logging.CRITICAL,
    }

    def handler(mode, context, message) -> None:
        qt_logger.log(levels.get(mode, logging.WARNING), "%s", message)

    qInstallMessageHandler(handler)
