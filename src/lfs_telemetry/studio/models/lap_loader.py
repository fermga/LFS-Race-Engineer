"""Background lap loader.

Opening a lap means parsing its CSV, computing the derived channels and
writing them to the lap cache: 130 ms and 15 MB of disk for a two-minute
lap that is not cached yet. All of it happens on a worker thread here,
including the first access to ``lap.enriched`` and to the lap axis; by
the time ``lap_loaded`` is emitted the lap has everything the tabs read
and the GUI thread only draws.

Several widgets ask for the same laps when the selection changes. The
requests are grouped by file: one load per file, however many asked for
it, and its result is announced once.

Signals (all emitted on the GUI thread):

``lap_loaded(path, lap)``
    A requested lap is ready. Once per file, with the path as it was
    requested (a file asked for under two spellings of its path is
    loaded once and announced under both).
``lap_failed(path, message)``
    A requested lap could not be loaded: the file cannot be read, it has
    no samples, or deriving its channels failed. Once per file, like
    ``lap_loaded``. Every consumer that waits for a lap must listen to
    this, or it waits for ever.
``batch_loaded(batch)``
    Nothing is left to load. ``batch`` is a :class:`LapBatch` with every
    lap that arrived (and every failure) since the previous one: a tab
    that listens to this instead of ``lap_loaded`` refreshes once for a
    whole selection.

The worker re-uses :meth:`WorkspaceState.load_lap`, so the in-memory and
on-disk caches are shared with the rest of the app.

While laps are being loaded Python's automatic garbage collector is
switched off (:mod:`lfs_telemetry.studio.worker_gc`): a collection that
started on a worker thread would destroy Qt objects there. It is switched
on again, and runs, when the batch is announced on the GUI thread.
"""

from __future__ import annotations

import contextlib
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QCoreApplication,
    QEventLoop,
    QObject,
    QRunnable,
    Qt,
    QThreadPool,
    Signal,
)

from ...telemetry.lap_cache import CacheKey
from ..i18n import tr
from ..worker_gc import GcPause

if TYPE_CHECKING:
    from ...telemetry import LapTelemetry

logger = logging.getLogger(__name__)


def NO_SAMPLES_MESSAGE() -> str:
    """What ``lap_failed`` says for a capture that has no samples."""
    return tr("The file has no telemetry samples.")


@dataclass(frozen=True)
class LapBatch:
    """What a batch of load requests ended with (payload of ``batch_loaded``).

    Both dictionaries are keyed by the path as it was requested. If
    requested again in the same batch, only its final outcome is kept.
    """

    #: The laps that were loaded.
    laps: dict[Path, LapTelemetry] = field(default_factory=dict)
    #: The files that could not be loaded, with the reason.
    failed: dict[Path, str] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.laps) + len(self.failed)


def _file_key(path: str | Path) -> str:
    """Identity of a file, whatever the spelling of its path."""
    return os.path.normcase(os.path.abspath(path))


def _prepare(lap: LapTelemetry) -> None:
    """Compute, on the calling thread, what the tabs read first from a lap."""
    _ = lap.enriched  # derives the channels and writes the lap cache
    _ = lap.facts
    _ = lap.summary
    _ = lap.axis
    _ = lap.time_s  # also builds lap.progress
    _ = lap.elapsed_s
    _ = lap.lap_span


@dataclass
class _Pending:
    paths: list[Path]
    requested_again: bool = False


class _Results(QObject):
    """Carries a worker's result to the GUI thread."""

    done = Signal(str, object, str, object)  # (file key, lap, error message, source version)


class _LoaderTask(QRunnable):
    """Loads one lap on a thread-pool worker."""

    def __init__(self, loader: LapLoader, key: str, path: Path) -> None:
        super().__init__()
        self.setAutoDelete(True)
        self._workspace = loader.workspace
        self._results = loader._results
        self._key = key
        self._path = path

    def run(self) -> None:
        lap: LapTelemetry | None = None
        error = ""
        version = None
        try:
            # Keep the initial version even if the read fails. A missing
            # file can appear before the GUI gets its queued result.
            version = CacheKey.for_path(self._path)
            lap = self._workspace.load_lap(self._path)
            if lap.is_empty:
                # An empty or header-only file: nothing to draw, and
                # nothing for the tabs to wait for.
                lap, error = None, NO_SAMPLES_MESSAGE()
            else:
                _prepare(lap)
        except Exception as exc:  # broad on purpose: any failure is reported, none is lost
            logger.warning("could not load %s: %s", self._path, exc)
            lap, error = None, str(exc) or type(exc).__name__
        # RuntimeError: the loader was deleted while this lap was loading.
        with contextlib.suppress(RuntimeError):
            self._results.done.emit(self._key, lap, error, version)


class LapLoader(QObject):
    """Submit lap-load jobs to a background pool and broadcast results.

    A small dedicated pool (default 2 workers) keeps loads concurrent
    enough to overlap I/O while preventing storms when the user clicks
    through 25 captures in rapid succession.
    """

    lap_loaded = Signal(Path, object)  # (path, LapTelemetry)
    lap_failed = Signal(Path, str)  # (path, error message)
    batch_loaded = Signal(object)  # (LapBatch)

    def __init__(self, workspace, max_workers: int = 2, parent=None) -> None:
        super().__init__(parent)
        self.workspace = workspace
        self._results = _Results(self)
        # Queued whatever the thread: results are always handled from the
        # event loop, after the code that made the requests has returned.
        self._results.done.connect(self._on_done, Qt.ConnectionType.QueuedConnection)
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(max(1, int(max_workers)))
        # File key -> the paths it was requested as (usually one).
        self._pending: dict[str, _Pending] = {}
        self._batch_laps: dict[Path, LapTelemetry] = {}
        self._batch_failed: dict[Path, str] = {}
        self._closed = False
        # No garbage collection on the workers: held while laps are loading.
        self._gc_pause = GcPause()
        # Not a method of ``self``: this runs while it is being destroyed.
        self.destroyed.connect(lambda *_, pause=self._gc_pause: pause.release())

    def request(self, path: str | Path) -> None:
        """Queue a lap load.

        Concurrent requests share one load per version of the file. All
        listeners receive the result for the most recent request.
        """
        if self._closed:
            return
        path = Path(path)
        key = _file_key(path)
        waiting = self._pending.get(key)
        if waiting is not None:
            if path not in waiting.paths:
                waiting.paths.append(path)
            waiting.requested_again = True
            return
        self._pending[key] = _Pending([path])
        self._gc_pause.hold()
        self._pool.start(_LoaderTask(self, key, path))

    def request_many(self, paths) -> None:
        for p in paths:
            self.request(p)

    def is_loading(self) -> bool:
        """``True`` while a requested lap has not been announced yet."""
        return bool(self._pending)

    def wait_idle(self, timeout_s: float = 30.0) -> bool:
        """Process events until every requested lap was announced (tests, scripts).

        Returns ``False`` if laps are still pending after ``timeout_s``.
        """
        deadline = time.monotonic() + timeout_s
        while self._pending:
            if time.monotonic() > deadline:
                return False
            QCoreApplication.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
            time.sleep(0.002)  # leave the processor (and the GIL) to the workers
        return True

    def shutdown(self, wait_ms: int = 2000) -> None:
        """Drain the pool on app close (best effort)."""
        self._closed = True
        self._pending.clear()
        self._batch_laps.clear()
        self._batch_failed.clear()
        self._pool.clear()
        self._pool.waitForDone(int(wait_ms))
        self._gc_pause.release()

    # ------------------------------------------------------------------
    # Results (GUI thread)
    # ------------------------------------------------------------------

    def _on_done(self, key: str, lap: object, error: str, version: CacheKey | None) -> None:
        if self._closed:
            return
        waiting = self._pending[key]
        # A rescan may have asked for a replacement while the old result
        # was still queued. Keep its aliases and announce the new read once.
        if waiting.requested_again and version != CacheKey.for_path(waiting.paths[0]):
            waiting.requested_again = False
            self._pool.start(_LoaderTask(self, key, waiting.paths[0]))
            return
        del self._pending[key]
        for path in waiting.paths:
            if self._closed:
                return
            if lap is None:
                self._batch_laps.pop(path, None)
                self._batch_failed[path] = error
                self.lap_failed.emit(path, error)
            else:
                # The signal carries ``object``: the worker sends a lap or None.
                self._batch_failed.pop(path, None)
                self._batch_laps[path] = lap  # type: ignore[assignment]
                self.lap_loaded.emit(path, lap)
        if self._pending:
            return
        # Every worker is done: the collector can run again, and what is
        # due is collected here, on the GUI thread.
        self._gc_pause.release()
        if self._batch_laps or self._batch_failed:
            batch = LapBatch(laps=self._batch_laps, failed=self._batch_failed)
            self._batch_laps, self._batch_failed = {}, {}
            self.batch_loaded.emit(batch)


__all__ = ["LapBatch", "LapLoader"]
