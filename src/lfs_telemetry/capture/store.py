"""The samples of a capture and the CSV files written from them."""

from __future__ import annotations

import contextlib
import os
from pathlib import Path

from ..telemetry.lap_slicer import write_per_lap_files
from ..telemetry.live import TelemetrySample
from ..telemetry.replay import write_csv_replay
from ..telemetry.session_naming import session_tag
from .status import StatusReporter


class SampleStore:
    """Keeps the captured samples and writes the per-lap and aggregate files.

    ``output`` is the path of the aggregate file; the per-lap files go next
    to it as ``<stem>_<session tag>_lapNN<suffix>``. A lap is written when
    it ends (:meth:`write_lap`), to a temporary name first, so that a
    reader never sees half a file. :meth:`flush` writes what is left when
    the capture stops.
    """

    def __init__(self, output: Path, status: StatusReporter) -> None:
        self.output = output
        self.status = status
        self.samples: list[TelemetrySample] = []
        #: index in ``samples`` of the first sample of the lap in progress
        self.lap_start = 0
        self.written_laps: set[int] = set()
        self._tag = ""

    def __len__(self) -> int:
        return len(self.samples)

    # -- the buffer --------------------------------------------------------

    def append(self, sample: TelemetrySample) -> None:
        self.samples.append(sample)

    def restart_from(self, sample: TelemetrySample) -> None:
        """Throw away everything captured so far; ``sample`` starts a lap."""
        self.samples = [sample]
        self.lap_start = 0

    def start_lap_at_last_sample(self) -> None:
        """The newest sample is the first of a new lap."""
        self.lap_start = len(self.samples) - 1

    # -- per-lap files -----------------------------------------------------

    def session_tag(self, reference: TelemetrySample | None = None) -> str:
        """``YYYYMMDD-HHMMSS_CAR_TRACK``, worked out once per capture."""
        if not self._tag:
            pool = self.samples or ([reference] if reference is not None else [])
            self._tag = session_tag(pool)
        return self._tag

    def lap_path(self, lap_index: int, tag: str) -> Path:
        tag_part = f"_{tag}" if tag else ""
        suffix = self.output.suffix or ".csv"
        return self.output.parent / f"{self.output.stem}{tag_part}_lap{lap_index:02d}{suffix}"

    def close_lap(self, lap_index: int, lap_ms: int | None) -> None:
        """Write the lap that ends before the newest sample, then start the next."""
        end = len(self.samples) - 1
        self.write_lap(lap_index, self.samples[self.lap_start : end], lap_ms)
        self.lap_start = end

    def write_lap(self, lap_index: int, samples: list[TelemetrySample], lap_ms: int | None) -> None:
        """Write one lap file atomically; a lap already written is left alone."""
        if not samples or lap_index in self.written_laps:
            return
        path = self.lap_path(lap_index, self.session_tag(samples[0]))
        tmp = path.with_name(path.name + ".part")
        try:
            rows = write_csv_replay(tmp, samples)
            os.replace(tmp, path)
        except BaseException as exc:
            self.status.say(
                f"streaming lap{lap_index:02d} write failed: {type(exc).__name__}: {exc}",
                "lap_write_failed",
                lap_index=lap_index,
            )
            with contextlib.suppress(OSError):
                tmp.unlink()
            return
        self.written_laps.add(lap_index)
        duration = f" ({lap_ms / 1000.0:.3f}s)" if lap_ms else ""
        self.status.say(
            f"wrote {rows} rows to {path} (streaming){duration}",
            "lap_written",
            lap_index=lap_index,
            path=str(path),
            rows=rows,
            lap_time_ms=lap_ms,
        )

    # -- the end of the capture -------------------------------------------

    def flush(self, *, per_lap: bool, include_out_lap: bool, aggregate: bool) -> None:
        """Write the laps not written yet and the aggregate file.

        Never raises: a capture that is being interrupted must not lose the
        files it can still write. Errors are reported instead.
        """
        if not self.samples:
            self.status.say("no samples buffered, nothing to write.", "nothing_to_write")
            return
        try:
            if per_lap:
                self._flush_laps(include_out_lap)
            if aggregate:
                rows = write_csv_replay(self.output, self.samples)
                self.status.say(
                    f"wrote {rows} rows to {self.output}",
                    "aggregate_written",
                    path=str(self.output),
                    rows=rows,
                )
        except BaseException as exc:
            self.status.say(f"flush failed: {type(exc).__name__}: {exc}", "flush_failed")

    def _flush_laps(self, include_out_lap: bool) -> None:
        written = write_per_lap_files(
            self.samples,
            out_dir=self.output.parent,
            stem=self.output.stem,
            suffix=self.output.suffix or ".csv",
            session_tag=self._tag or session_tag(self.samples),
            include_out_lap=include_out_lap,
            skip_lap_indices=self.written_laps,
        )
        new_writes = [w for w in written if w[2] > 0]
        if not written:
            self.status.say(
                "WARNING: no full lap recovered from buffer "
                "(need at least 2 line crossings in current_lap_dist_m).",
                "no_lap_recovered",
            )
        elif not new_writes:
            self.status.say(
                f"flush: {len(self.written_laps)} lap(s) already streamed; nothing new to write.",
                "nothing_new",
            )
        for path, lap, rows in new_writes:
            duration = f" ({lap.lap_ms / 1000.0:.3f}s)" if lap.lap_ms else ""
            self.status.say(
                f"wrote {rows:5d} rows to {path}"
                f" [d_max={lap.distance_m:.1f}m, dur={lap.duration_s:.2f}s]{duration}",
                "lap_written",
                lap_index=lap.lap_index,
                path=str(path),
                rows=rows,
                lap_time_ms=lap.lap_ms,
            )
