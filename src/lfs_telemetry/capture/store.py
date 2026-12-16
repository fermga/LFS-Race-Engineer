"""The samples of a capture and the CSV files written from them."""

from __future__ import annotations

import contextlib
import os
from pathlib import Path

from ..telemetry.lap_slicer import LapRecord, lap_file_path
from ..telemetry.live import TelemetrySample
from ..telemetry.replay import write_csv_replay
from ..telemetry.session_naming import session_tag
from .status import StatusReporter


class SampleStore:
    """Keeps the recorded samples and writes the per-lap and session files.

    ``output`` is the path of the session file; the per-lap files go next
    to it as ``<stem>_<session tag>_lapNN<suffix>``. A lap is written when
    the tracker has sealed it (:meth:`write_lap`), to a temporary name
    first, so that a reader never sees half a file.

    Recording may start after the first sample fed to the lap tracker (a
    capture that discards its first laps): ``first_row`` is the tracker's
    row number of the first sample kept.
    """

    def __init__(self, output: Path, status: StatusReporter) -> None:
        self.output = output
        self.status = status
        self.samples: list[TelemetrySample] = []
        self.first_row: int | None = None
        self.written_laps: set[int] = set()
        self._tag = ""

    def __len__(self) -> int:
        return len(self.samples)

    def append(self, sample: TelemetrySample, row: int) -> None:
        """Keep ``sample``, the ``row``-th the tracker was fed."""
        if self.first_row is None:
            self.first_row = row
        self.samples.append(sample)

    def lap_samples(self, lap: LapRecord) -> list[TelemetrySample]:
        """The recorded samples of ``lap``."""
        if self.first_row is None or lap.end_row is None:
            return []
        start = max(0, lap.start_row - self.first_row)
        end = max(0, lap.end_row - self.first_row)
        return self.samples[start:end]

    def session_tag(self) -> str:
        """``YYYYMMDD-HHMMSS_CAR_TRACK``, worked out once per capture."""
        if not self._tag:
            self._tag = session_tag(self.samples)
        return self._tag

    def write_lap(self, lap: LapRecord) -> None:
        """Write the file of a sealed lap atomically."""
        samples = self.lap_samples(lap)
        if not samples or lap.index in self.written_laps:
            return
        path = lap_file_path(
            self.output.parent,
            self.output.stem,
            self.session_tag(),
            lap.index,
            self.output.suffix or ".csv",
        )
        tmp = path.with_name(path.name + ".part")
        try:
            rows = write_csv_replay(tmp, samples)
            os.replace(tmp, path)
        except BaseException as exc:
            self.status.say(
                f"streaming lap{lap.index:02d} write failed: {type(exc).__name__}: {exc}",
                "lap_write_failed",
                lap_index=lap.index,
            )
            with contextlib.suppress(OSError):
                tmp.unlink()
            return
        self.written_laps.add(lap.index)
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

    def write_session(self) -> None:
        """Write the session file: every recorded sample.

        Never raises: a capture that is being interrupted must not lose the
        files it can still write. Errors are reported instead.
        """
        try:
            rows = write_csv_replay(self.output, self.samples)
        except BaseException as exc:
            self.status.say(f"flush failed: {type(exc).__name__}: {exc}", "flush_failed")
            return
        self.status.say(
            f"wrote {rows} rows to {self.output}",
            "session_written",
            path=str(self.output),
            rows=rows,
        )
