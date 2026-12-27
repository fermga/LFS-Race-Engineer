"""The laps of the capture under way, reduced on a thread of their own.

Studio records every lap in a file. In engineer mode the page of Observer
lists the laps of the session as they are driven and compares two of them
(:mod:`lfs_telemetry.telemetry.session_laps`). Reading a lap and working
out its channels takes about a tenth of a second, and the thread that
would do it by default is the one that draws the overlay sixty times a
second. :class:`LapsFeed` does it on a thread of its own, one lap at a
time, and hands what the page needs to whoever serves it (a
:class:`LapsSink`: the Observer server).

The caller only says which lap file the capture wrote last
(:meth:`LapsFeed.offer`). The feed looks in the folder of that file, so a
lap the caller never named (two laps written between two looks, the laps
of a stint that was under way when engineer mode was switched on) is
taken in too.

No Qt in here.
"""

from __future__ import annotations

import contextlib
import logging
import os
import queue
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from ..telemetry.lap import LapTelemetry
from ..telemetry.lap_files import lap_index_of
from ..telemetry.session_laps import SessionLaps

__all__ = ["READ_TRIES", "LapsFeed", "LapsSink"]

_LOG = logging.getLogger(__name__)

#: Times a lap file is read before it is given up: another program may
#: hold a file that has just been written.
READ_TRIES = 3


class LapsSink(Protocol):
    """Who serves the laps (the Observer server)."""

    def set_lap(self, lap_id: int, document: dict[str, Any]) -> None:
        """One lap whole, to be asked for by its ``id``."""

    def set_laps(self, listing: dict[str, Any] | None) -> None:
        """The list of the laps. ``None``: there are none any more, forget every lap."""


def _lap_files(folder: Path) -> list[Path]:
    """The lap files of ``folder``, the newest lap first. Not the ones still being written."""
    try:
        entries = list(folder.iterdir())
    except OSError:
        return []
    numbered = [
        (number, path)
        for path in entries
        if path.suffix.lower() == ".csv" and (number := lap_index_of(path.name)) is not None
    ]
    return [path for _number, path in sorted(numbered, key=lambda item: item[0], reverse=True)]


def _read_uncached(path: Path) -> LapTelemetry:
    return LapTelemetry.from_csv(path, cache=False)


def _below_normal() -> None:
    """Let the threads that draw go first (Windows; elsewhere the default will do)."""
    if sys.platform != "win32":
        return
    with contextlib.suppress(Exception):  # a courtesy, never a reason to fail
        import ctypes

        kernel = ctypes.windll.kernel32
        kernel.SetThreadPriority(kernel.GetCurrentThread(), -1)  # THREAD_PRIORITY_BELOW_NORMAL


class LapsFeed:
    """Reduce the lap files of a capture as they are written and hand them to ``sink``.

    :meth:`offer` and :meth:`reset` are for the thread that owns the feed
    (Studio's own) and return at once; the files are read on a thread the
    feed starts with the first lap. ``sink`` is called from that thread,
    a lap before the list that names it. :attr:`revision` changes every
    time the list does: publish it with the live data so a page knows
    when to ask for the list again.

    ``read`` loads a lap file. By default without the lap cache of
    Studio: every lap of a race would go into it once, each pushing out a
    lap the user works on, and writing an entry holds every other thread
    for the time of a frame.
    """

    def __init__(
        self,
        sink: LapsSink,
        *,
        read: Callable[[Path], LapTelemetry] = _read_uncached,
    ) -> None:
        self._sink = sink
        self._read = read
        # Guards what follows and every call to the sink, so that nothing
        # read before a reset is served after it.
        self._lock = threading.Lock()
        self._epoch = 0
        self._session = SessionLaps()
        self._seen: set[str] = set()
        self._tries: dict[str, int] = {}
        self._revision = 0
        # Only the owner's thread touches these three.
        self._offered = ""
        self._thread: threading.Thread | None = None
        self._closed = False
        self._folders: queue.SimpleQueue[tuple[int, Path] | None] = queue.SimpleQueue()
        self._idle = threading.Event()
        self._idle.set()

    @property
    def revision(self) -> int:
        """A number that changes whenever the list of laps does (0: there is no list)."""
        return self._revision

    def offer(self, path: str | Path | None) -> None:
        """The newest lap file of the capture (``None`` or empty: none yet). Returns at once."""
        text = str(path) if path else ""
        if not text or text == self._offered or self._closed:
            return
        self._offered = text
        self._idle.clear()
        self._folders.put((self._epoch, Path(text).parent))
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="observer-laps", daemon=True)
            self._thread.start()

    def reset(self) -> None:
        """Forget every lap: another driver, another session, engineer mode switched off.

        The sink is told at once. A lap that was being read is not served.
        """
        if not self._offered and not self._revision:
            return  # nothing was taken in since the last time
        self._offered = ""
        with self._lock:
            self._epoch += 1
            had_laps = self._revision != 0
            self._session = SessionLaps()
            self._seen.clear()
            self._tries.clear()
            self._revision = 0
            if had_laps:
                self._sink.set_laps(None)

    def wait(self, timeout: float | None = None) -> bool:
        """Block until every lap offered so far has been dealt with. ``False`` on timeout."""
        return self._idle.wait(timeout)

    def close(self) -> None:
        """Stop the thread. The feed takes no more laps."""
        self._closed = True
        thread, self._thread = self._thread, None
        if thread is not None:
            with self._lock:
                self._epoch += 1  # whatever it is reading is not served
            self._folders.put(None)
            thread.join(timeout=5.0)

    # ------------------------------------------------------------------
    # The thread of the feed
    # ------------------------------------------------------------------

    def _run(self) -> None:
        _below_normal()
        while True:
            item = self._folders.get()
            if item is None:
                self._idle.set()
                return
            epoch, folder = item
            try:
                self._take_folder(epoch, folder)
            except Exception:  # a lap that cannot be reduced must not end the feed
                _LOG.exception("could not reduce the laps of the capture")
            if self._folders.empty():
                self._idle.set()

    def _take_folder(self, epoch: int, folder: Path) -> None:
        for path in _lap_files(folder):
            key = os.path.normcase(str(path))
            with self._lock:
                if epoch != self._epoch:
                    return
                if key in self._seen or self._tries.get(key, 0) >= READ_TRIES:
                    continue
                session = self._session
            try:
                lap = self._read(path)
                if not session.accepts(lap):
                    # Another car or another track: the list starts again.
                    session = SessionLaps()
                    restart = True
                else:
                    restart = False
                taken = session.add(lap)
                listing = session.listing() if taken is not None else None
            except Exception:
                with self._lock:
                    if epoch == self._epoch:
                        self._tries[key] = self._tries.get(key, 0) + 1
                _LOG.warning("could not read a lap of the capture (%s)", path.name, exc_info=True)
                continue
            with self._lock:
                if epoch != self._epoch:
                    return
                self._seen.add(key)
                if taken is None or listing is None:
                    continue  # not a whole, timed lap: Studio shows it, the page does not
                if restart:
                    self._session = session
                    self._sink.set_laps(None)
                self._revision = max(self._revision + 1, time.monotonic_ns() // 1000)
                lap_id, document = taken
                self._sink.set_lap(lap_id, document)
                self._sink.set_laps({"revision": self._revision, **listing})
