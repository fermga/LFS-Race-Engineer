"""The per-lap files of a capture, written row by row.

A lap file is filled while its lap is driven, under a temporary name, and
gets its real name once the lap is final (sealed by the
:class:`~lfs_telemetry.telemetry.lap_slicer.LapTracker`): a reader that
lists the folder sees whole laps only, and nothing has to be kept in
memory. The live capture and ``reslice`` both write their lap files
through :class:`LapFileSet`, with the same rows, so they write the same
files.
"""

from __future__ import annotations

import contextlib
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import IO

from .lap_slicer import LapRecord, lap_file_path, lap_gets_file

#: Suffix of a lap file that is still being written.
PART_SUFFIX = ".part"


@dataclass(slots=True)
class _OpenLap:
    path: Path
    fp: IO[str]
    rows: int = 0


class LapFileSet:
    """Writes one file per lap, a row at a time.

    ``session_tag`` goes into the file names
    (``<stem>[_<tag>]_lapNN<suffix>``); it may be a function, called when
    the first file gets its name, for a tag that is not known when the
    capture starts (the car and the track). ``head`` is the text every file
    starts with: the preamble and the column header. ``include_incomplete``
    says whether the pieces that are not complete laps get a file
    (:func:`~lfs_telemetry.telemetry.lap_slicer.lap_gets_file`).
    ``part_token`` makes the temporary names of this capture its own.
    """

    def __init__(
        self,
        out_dir: Path,
        stem: str,
        *,
        suffix: str = ".csv",
        session_tag: str | Callable[[], str] = "",
        head: str,
        include_incomplete: bool = False,
        part_token: str = "",
    ) -> None:
        self.out_dir = out_dir
        self.stem = stem
        self.suffix = suffix
        self.head = head
        self.include_incomplete = include_incomplete
        self._session_tag = session_tag
        self._part_token = part_token
        self._open: dict[int, _OpenLap] = {}
        #: ``(path, lap, rows)`` of every file written, in the order of sealing.
        self.written: list[tuple[Path, LapRecord, int]] = []

    @property
    def session_tag(self) -> str:
        if callable(self._session_tag):
            self._session_tag = self._session_tag()
        return self._session_tag

    def _part_path(self, lap_index: int) -> Path:
        token = f"_{self._part_token}" if self._part_token else ""
        name = f"{self.stem}{token}_lap{lap_index:02d}{self.suffix}{PART_SUFFIX}"
        return self.out_dir / name

    def write(self, lap_index: int, line: str) -> None:
        """Append ``line`` (a CSV row with its line ending) to lap ``lap_index``."""
        lap = self._open.get(lap_index)
        if lap is None:
            self.out_dir.mkdir(parents=True, exist_ok=True)
            path = self._part_path(lap_index)
            lap = self._open[lap_index] = _OpenLap(
                path, path.open("w", newline="", encoding="utf-8")
            )
            lap.fp.write(self.head)
        lap.fp.write(line)
        lap.rows += 1

    def flush(self) -> None:
        """Hand what was written so far to the operating system."""
        for lap in self._open.values():
            lap.fp.flush()

    def seal(self, lap: LapRecord) -> Path | None:
        """``lap`` is final: give its file its name, or drop it.

        Returns the path of the file, or ``None`` when the lap gets none
        (not complete and not asked for, or without rows).
        """
        current = self._open.pop(lap.index, None)
        if current is None:
            return None
        current.fp.close()
        if not lap_gets_file(lap, include_incomplete=self.include_incomplete):
            with contextlib.suppress(OSError):
                current.path.unlink()
            return None
        path = lap_file_path(self.out_dir, self.stem, self.session_tag, lap.index, self.suffix)
        os.replace(current.path, path)
        self.written.append((path, lap, current.rows))
        return path

    def close(self) -> None:
        """Drop the files of laps that were never sealed."""
        for lap in self._open.values():
            lap.fp.close()
            with contextlib.suppress(OSError):
                lap.path.unlink()
        self._open.clear()
