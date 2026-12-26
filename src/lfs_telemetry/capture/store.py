"""The files of a capture, written while it runs.

Nothing of a capture is kept in memory: each sample is handed to
:class:`CaptureFiles`, which appends its row to the session file and to
the file of its lap. Formatting and writing happen on a thread of their
own, so the loop that receives the samples never waits for the disk (a lap
of 10 000 rows took 0.7 s to write, during which nothing was received).

What is on disk is never more than :data:`FLUSH_INTERVAL_S` behind: a
capture that is killed keeps its session file up to about a second before
the kill, and every lap that had ended.
"""

from __future__ import annotations

import contextlib
import queue
import threading
import time
from pathlib import Path
from typing import Any

from ..telemetry.csv_meta import KIND_SESSION
from ..telemetry.lap_files import (
    LapFileSet,
    StreamedCsv,
    recover_unfinished_laps,
    remove_unfinished_laps,
    span_seconds,
    utc_now_text,
)
from ..telemetry.lap_slicer import LapRecord
from ..telemetry.live import TelemetrySample
from ..telemetry.replay import RowFormatter
from ..telemetry.session_naming import safe_token, timestamp_tag
from .status import StatusReporter

#: Seconds between two flushes of the open files to the operating system.
FLUSH_INTERVAL_S = 1.0

# What the capture loop asks of the writer thread.
_ROW = 0  # (kind, sample, lap index, new stint start time or None)
_SEAL = 1  # (kind, lap record)
_SYNC = 2  # (kind, threading.Event): flush, then set the event
_STOP = 3  # (kind,)


class CaptureFiles:
    """Writes the session file and the per-lap files of one capture.

    ``output`` is the path of the session file; the per-lap files go next
    to it as ``<stem>_<YYYYMMDD-HHMMSS>_<CAR>_<TRACK>_lapNN<suffix>``, or,
    with ``lap_folders``, inside the folders of their circuit, car and stint
    (:mod:`~lfs_telemetry.telemetry.lap_folders`). ``session_file`` and
    ``per_lap`` say which of the two kinds are written; ``include_incomplete``
    whether the pieces that are not complete laps get a file.

    The capture loop calls :meth:`add` for every recorded sample, with the
    number of its lap, :meth:`seal` when the lap tracker has sealed a lap,
    and :meth:`close` at the end. None of them waits for the disk, except
    :meth:`close` (and :meth:`sync`), which return when everything is
    written.
    """

    def __init__(
        self,
        output: Path,
        status: StatusReporter,
        *,
        session_file: bool = True,
        per_lap: bool = False,
        include_incomplete: bool = False,
        lap_stem: str | None = None,
        lap_folders: bool = False,
        flush_interval_s: float = FLUSH_INTERVAL_S,
    ) -> None:
        self.output = output
        self.status = status
        self.flush_interval_s = flush_interval_s
        #: Rows handed over so far (they may not be on disk yet).
        self.rows = 0
        #: A fatal writer error stops recording, but the queue still drains.
        self.error: BaseException | None = None
        #: Samples that could not be turned into a row, and were left out.
        self.unwritable = 0
        self._write_session = session_file
        self._formatter = RowFormatter()
        self._session: StreamedCsv | None = None
        self._session_rows = 0
        self._session_meta: dict[str, Any] = {}
        self._first_ms: int | None = None
        self._last_ms: int | None = None
        self._car = ""
        self._track = ""
        self._stint_started: str | None = None
        self._laps: LapFileSet | None = None
        if per_lap:
            suffix = output.suffix or ".csv"
            stem = safe_token(lap_stem, extra_allowed="-_") if lap_stem else output.stem
            # A capture that was killed could not tidy up after itself.
            if lap_folders:
                kept = recover_unfinished_laps(output.parent, suffix, in_folders=True)
                if kept:
                    status.say(
                        f"kept {len(kept)} unfinished lap(s) of an earlier capture",
                        "unfinished_laps_kept",
                        files=len(kept),
                    )
            elif stale := remove_unfinished_laps(output.parent, stem, suffix):
                status.say(
                    f"removed {stale} unfinished lap file(s) left by an earlier capture",
                    "stale_parts_removed",
                    files=stale,
                )
            self._laps = LapFileSet(
                output.parent,
                stem,
                suffix=suffix,
                schema_line=self._formatter.schema_line,
                header_line=self._formatter.header_line,
                include_incomplete=include_incomplete,
                in_folders=lap_folders,
            )
        self._queue: queue.SimpleQueue[tuple[Any, ...]] = queue.SimpleQueue()
        self._thread: threading.Thread | None = None
        self._closed = False

    # -- called by the capture loop ---------------------------------------

    def add(self, sample: TelemetrySample, lap_index: int, *, new_stint: bool = False) -> None:
        """Record ``sample`` as a row of the session and of lap ``lap_index``."""
        if not sample.is_complete or self._closed:
            return
        self.rows += 1
        # Timestamp the first recorded sample, not the wait for LFS or
        # the later moment when the writer finishes the previous lap.
        started = timestamp_tag() if self.rows == 1 or new_stint else None
        self._put((_ROW, sample, lap_index, started))

    def seal(self, lap: LapRecord) -> None:
        """``lap`` is final: its file gets its name (or is dropped)."""
        if self._laps is not None and not self._closed:
            self._put((_SEAL, lap))

    def sync(self) -> None:
        """Wait until everything handed over so far is on disk."""
        if self._thread is None or self._closed:
            return
        done = threading.Event()
        self._put((_SYNC, done))
        done.wait()

    def close(self) -> None:
        """Write what is left, close the files and say what was written."""
        if self._closed:
            return
        self._closed = True
        if self._thread is not None:
            self._queue.put((_STOP,))
            self._thread.join()
        if self.unwritable:
            self.status.say(
                f"WARNING: {self.unwritable} sample(s) could not be written and were left out",
                "unwritable_samples",
                samples=self.unwritable,
            )
        if self.rows == 0:
            self.status.say("no samples buffered, nothing to write.", "nothing_to_write")
        elif self._write_session and self._session_rows and self.error is None:
            self.status.say(
                f"wrote {self._session_rows} rows to {self.output}",
                "session_written",
                path=str(self.output),
                rows=self._session_rows,
            )

    def _put(self, item: tuple[Any, ...]) -> None:
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="capture-writer", daemon=True)
            self._thread.start()
        self._queue.put(item)

    # -- the writer thread ------------------------------------------------

    def _run(self) -> None:
        last_flush = time.monotonic()
        while True:
            try:
                item = self._queue.get(timeout=self.flush_interval_s)
            except queue.Empty:
                item = None
            stop = item is not None and item[0] == _STOP
            try:
                if item is not None and not stop and self.error is None:
                    self._handle(item)
                now = time.monotonic()
                if stop:
                    self._finish()
                elif self.error is None and (
                    item is None or now - last_flush >= self.flush_interval_s
                ):
                    last_flush = now
                    self._flush()
            except BaseException as exc:
                # Disk full, folder gone... Keep taking items so that the
                # capture loop never blocks, and say so once.
                if self.error is None:
                    self.error = exc
                    self.status.say(f"flush failed: {type(exc).__name__}: {exc}", "write_failed")
            finally:
                if item is not None and item[0] == _SYNC:
                    item[1].set()
            if stop:
                return

    def _handle(self, item: tuple[Any, ...]) -> None:
        kind = item[0]
        if kind == _ROW:
            if item[3] is not None:
                self._stint_started = item[3]
            self._write_row(item[1], item[2])
        elif kind == _SEAL:
            self._seal(item[1])
        elif kind == _SYNC:
            self._flush()

    def _write_row(self, sample: TelemetrySample, lap_index: int) -> None:
        try:
            line = self._formatter.line(sample)
        except (TypeError, ValueError):
            self.unwritable += 1  # a value that is not a number: skip the sample
            return
        self._note_identity(sample)
        if self._write_session:
            if self._session is None:
                self._open_session(lap_index)
            assert self._session is not None
            self._session.write(line)
            self._session_rows += 1
            if self._first_ms is None:
                self._first_ms = sample.time_ms
            self._last_ms = sample.time_ms
        if self._laps is not None:
            self._laps.write(lap_index, line, stint_started=self._stint_started)

    def _open_session(self, first_lap_index: int) -> None:
        """Create the session file, with what is known of it so far."""
        self.output.parent.mkdir(parents=True, exist_ok=True)
        self._session_meta = {
            "kind": KIND_SESSION,
            "car": self._car or None,
            "track": self._track or None,
            "created_utc": utc_now_text(),
            # A capture that discards its first laps starts its file at a
            # finish crossing: reslice must know which lap that is.
            "first_lap_index": first_lap_index if first_lap_index > 0 else None,
        }
        self._session = StreamedCsv(
            self.output,
            self._formatter.schema_line,
            self._formatter.header_line,
            self._session_meta,
        )

    def _note_identity(self, sample: TelemetrySample) -> None:
        """Follow the car and the track: file names and ``# meta`` lines."""
        car = sample.outgauge.car if sample.outgauge is not None else ""
        context = sample.recorded_context
        track = context.track if context is not None else None
        if not self._car and car:
            self._car = car  # The aggregate file describes the start of the recording.
        if not self._track and track:
            self._track = track
        if self._laps is not None:
            self._laps.car = car or None
            self._laps.track = track or None

    def _seal(self, lap: LapRecord) -> None:
        assert self._laps is not None
        try:
            path = self._laps.seal(lap)
        except OSError as exc:
            self.status.say(
                f"streaming lap{lap.index:02d} write failed: {type(exc).__name__}: {exc}",
                "lap_write_failed",
                lap_index=lap.index,
            )
            return
        if path is None:
            return
        rows = self._laps.written[-1][2]
        duration = f" ({lap.lap_time_ms / 1000.0:.3f}s)" if lap.lap_time_ms else ""
        self.status.say(
            f"wrote {rows} rows to {path} (streaming){duration}",
            "lap_written",
            lap_index=lap.index,
            path=str(path),
            rows=rows,
            lap_time_ms=lap.lap_time_ms,
            complete=lap.complete,
        )

    def _flush(self) -> None:
        if self._session is not None:
            self._session.flush()
        if self._laps is not None:
            self._laps.flush()

    def _finish(self) -> None:
        # Attempt both closes even if the final flush or header rewrite fails.
        # Let the writer report the failure instead of claiming a complete CSV.
        with contextlib.ExitStack() as closing:
            if self._laps is not None:
                # Never seal a truncated lap just because the car crossed
                # the line after the writer had stopped accepting rows.
                closing.callback(self._laps.close, keep_parts=self.error is not None)
            if self._session is not None:
                final = {
                    **self._session_meta,
                    "car": self._car or None,
                    "track": self._track or None,
                    "samples": self._session_rows,
                    "duration_s": span_seconds(self._first_ms, self._last_ms),
                }
                closing.callback(self._session.close, final)
            self._flush()
