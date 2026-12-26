"""QApplication factory, theme bootstrap and the garbage collector's thread.

Studio loads laps in worker threads that run Python (pandas reads the
file, the enrichment computes the derived channels). Python's cyclic
garbage collector starts in whichever thread happens to allocate the
object that crosses its threshold, so it can start in one of those
workers, and then that thread destroys the Qt objects that are garbage at
that moment. See :class:`GuiThreadCollector` for what that leads to and
what :func:`create_app` does about it.
"""

from __future__ import annotations

import gc
from collections.abc import Sequence

from PySide6.QtCore import QObject, QTimer
from PySide6.QtWidgets import QApplication
from shiboken6 import isValid

from ..lfs_paths import QSETTINGS_DOMAIN
from ..user_dirs import APP_NAME
from . import __version__
from .i18n import install_translator
from .theme import apply_dark_palette, configure_pyqtgraph

# Mark left on the QApplication by ``create_app`` (a dynamic property).
_THEMED = "lfsRaceEngineerThemed"

# How often the GUI thread looks whether a garbage collection is due.
_GC_CHECK_INTERVAL_MS = 1000


class GuiThreadCollector(QObject):
    """Runs Python's cyclic garbage collector in the GUI thread, and only there.

    A collection that starts in a lap-loader thread destroys the Qt
    objects it finds unreachable: plain ``QObject``s in that thread,
    widgets by handing them to the GUI thread, which deletes them while
    holding the interpreter lock. Both threads are then tearing down
    connected objects at once, and they can stop each other for good:
    the worker, inside ``QObject::~QObject`` with Qt's signal lock, waits
    for the interpreter lock (the destructor calls back into a wrapped
    object); the GUI thread holds the interpreter lock and waits for
    that signal lock. The window freezes. It was seen, with the native
    stacks of both threads, on a selection made while two laps were
    loading.

    So, for as long as this object lives, the automatic collector is
    switched off and a timer of the GUI thread collects instead, when the
    counts the automatic one goes by say it is due. It is the remedy
    pyqtgraph ships as ``pyqtgraph.util.garbage_collector``, with the
    older generations collected by the amount of new objects rather than
    by the number of timer ticks, so a busy second is followed by a full
    collection as it would have been.
    """

    def __init__(
        self, parent: QObject | None = None, interval_ms: int = _GC_CHECK_INTERVAL_MS
    ) -> None:
        super().__init__(parent)
        # Whether to give the automatic collector back in ``shutdown``.
        self._restore = gc.isenabled()
        gc.disable()
        # Objects created since the last collection of the middle
        # generation and since the last full one.
        self._since_middle = 0
        self._since_full = 0
        self._timer = QTimer(self)
        self._timer.setInterval(int(interval_ms))
        self._timer.timeout.connect(self.collect_due)
        self._timer.start()

    @property
    def active(self) -> bool:
        """False once :meth:`shutdown` was called."""
        return self._timer.isActive()

    def collect_due(self) -> int:
        """Collect what the automatic collector would have collected by now.

        Returns the generation collected (0, 1 or 2), or -1 when nothing
        was due. Must be called from the GUI thread; the timer does, and
        so can code that runs without an event loop.
        """
        young_limit, middle_limit, old_limit = gc.get_threshold()
        created = gc.get_count()[0]
        if young_limit <= 0 or created <= young_limit:
            return -1
        # The automatic collector looks at the youngest generation every
        # ``young_limit`` new objects, at the middle one every
        # ``middle_limit`` times it does that, and at everything every
        # ``old_limit`` times it does the middle one.
        self._since_middle += created
        self._since_full += created
        middle_due = young_limit * max(middle_limit, 1)
        generation = 0
        if self._since_full > middle_due * max(old_limit, 1):
            generation = 2
            self._since_middle = self._since_full = 0
        elif self._since_middle > middle_due:
            generation = 1
            self._since_middle = 0
        gc.collect(generation)
        return generation

    def shutdown(self) -> None:
        """Stop collecting and give the automatic collector back, if it was on."""
        self._timer.stop()
        if self._restore:
            self._restore = False
            gc.enable()


# The collector of the application, once ``create_app`` has run.
_collector: GuiThreadCollector | None = None


def collect_due_garbage() -> int:
    """Run the collection that is due, as the collector's timer would.

    For code that has no event loop to fire that timer: a test run calls
    it between tests. Returns the generation collected, or -1 when
    nothing was due or :func:`create_app` has not run. GUI thread only.
    """
    collector = _collector
    if collector is None or not isValid(collector) or not collector.active:
        return -1
    return collector.collect_due()


def _confine_garbage_collection(app: QApplication) -> None:
    """Have the application's :class:`GuiThreadCollector` in place, once."""
    global _collector
    if _collector is None or not isValid(_collector) or not _collector.active:
        _collector = GuiThreadCollector(app)


def create_app(argv: Sequence[str] | None = None) -> QApplication:
    """Return a configured :class:`QApplication`.

    Idempotent: if a ``QApplication`` already exists (e.g. inside the
    test runner) it is reused; the theme is applied to it once, and the
    translator is replaced only when the language setting changed. From the
    first call on, garbage is collected in the GUI thread only (see
    :class:`GuiThreadCollector`).
    """
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        app = QApplication(list(argv or []))
    _confine_garbage_collection(app)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setOrganizationName(APP_NAME)
    app.setOrganizationDomain(QSETTINGS_DOMAIN)
    # Style, palette and style sheet are applied once per application:
    # applying them again re-polishes every widget that exists, which took
    # seconds per call in a process that had built many windows (a test
    # run), for no change.
    if not app.property(_THEMED):
        # Imported here: the package of the widgets imports half of Studio.
        from .widgets._type import register_typefaces

        app.setStyle("Fusion")
        register_typefaces()
        apply_dark_palette(app)
        configure_pyqtgraph()
        app.setProperty(_THEMED, True)
    # Puts the application in the language that is set. It does nothing
    # when that language is already installed (swapping translators makes
    # every widget retranslate).
    install_translator(app)
    return app


__all__ = ["GuiThreadCollector", "collect_due_garbage", "create_app"]
