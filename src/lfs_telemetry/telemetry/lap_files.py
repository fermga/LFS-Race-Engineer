"""Telemetry files written row by row: the session file and the lap files.

A file that is written while its data arrives does not know, when it is
opened, what its ``# meta`` line will say (how many rows, how long, the lap
time). :class:`StreamedCsv` therefore reserves the line, padded with spaces
to a fixed width, and writes it again when the file is closed. Until then
the line holds what was known at the start, so a file whose capture was
killed still says what it is.

A lap file is filled under a temporary name and gets its real name once
the lap is final (sealed by the
:class:`~lfs_telemetry.telemetry.lap_slicer.LapTracker`): a reader that
lists the folder sees whole laps only. The live capture and ``reslice``
both write their lap files through :class:`LapFileSet`, with the same
rows, so they write the same files.

The name of a lap file ends in ``_lapNN``: two digits up to lap 99, as
many as it takes from lap 100 on (``_lap07``, ``_lap123``).
:func:`lap_index_of` reads the number back; nothing else should parse
the name by hand. A capture that is killed leaves the temporary file of
its lap in progress behind: :func:`recover_unfinished_laps` makes a lap of
what is in it, and :func:`remove_unfinished_laps` clears it when the next
capture starts in the same folder.
"""

from __future__ import annotations

import contextlib
import os
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .csv_meta import KIND_LAP, format_meta_line, read_preamble
from .lap_folders import lap_folder
from .lap_slicer import LapRecord, lap_file_path, lap_gets_file
from .session_naming import session_tag as make_session_tag

#: Suffix of a lap file that is still being written.
PART_SUFFIX = ".part"
#: The lap number at the end of a lap file's name, before the extension(s):
#: at least two digits, more from lap 100 on.
LAP_NAME_RE = re.compile(r"_lap(\d{2,})(?=(?:\.[A-Za-z0-9]+)+$)")
# What a capture puts in the temporary name of a lap: when its stint began.
_PART_TOKEN = r"(?:_\d{8}-\d{6})?"
_PART_NAME = re.compile(r"(?P<stem>.+)_(?P<stint>\d{8}-\d{6})_lap(?P<lap>\d{2,})")
#: Characters reserved for the ``# meta`` line, its line break included.
META_WIDTH = 256
# Keys left out, in this order, if a meta line would not fit in the width.
_DROP_IF_TOO_LONG = ("track", "car", "created_utc", "duration_s")


def lap_index_of(name: str | Path) -> int | None:
    """The lap number in the name of a lap file, or ``None`` if it has none.

    ``stint_20260705-105953_XFG_BL1_lap01.csv`` gives 1,
    ``stint_lap123.csv`` 123, and so does the temporary name of either
    (``....csv.part``). A session file (``stint.csv``) gives ``None``.
    """
    match = LAP_NAME_RE.search(Path(name).name)
    return int(match.group(1)) if match else None


def remove_unfinished_laps(out_dir: Path, stem: str, suffix: str = ".csv") -> int:
    """Delete the temporary lap files a killed capture left in ``out_dir``.

    Only the files of captures with the same ``stem`` and ``suffix`` are
    touched (``<stem>[_<start time>]_lapNN<suffix>.part``): they are what
    a capture started with the same output would otherwise leave lying
    around for ever. A file that cannot be deleted is left alone. Returns
    how many were deleted.
    """
    pattern = re.compile(
        rf"{re.escape(stem)}{_PART_TOKEN}_lap\d{{2,}}{re.escape(suffix)}{re.escape(PART_SUFFIX)}"
    )
    removed = 0
    try:
        candidates = [p for p in out_dir.iterdir() if pattern.fullmatch(p.name)]
    except OSError:
        return 0
    for path in candidates:
        with contextlib.suppress(OSError):
            path.unlink()
            removed += 1
    return removed


def recover_unfinished_laps(
    out_dir: Path, suffix: str = ".csv", *, in_folders: bool = False
) -> list[Path]:
    """Keep the laps a capture was still writing when it was killed.

    Each ``..._lapNN<suffix>.part`` in ``out_dir`` becomes ``..._lapNN<suffix>``
    and its ``# meta`` line says the lap is incomplete. With ``in_folders`` it
    gets the name and the folder :class:`LapFileSet` would have given it.
    Without a whole-session file these temporary files are the only copy of
    what was driven after the last line crossing. A file without a whole row
    is deleted, a torn last row is dropped and nothing already on disk is
    replaced. The file of a capture that is still running is left alone (on
    Windows, where nobody else can move it). The temporary file is the last
    thing to go: a recovery that cannot finish leaves it for the next one.
    Returns the laps recovered.
    """
    pattern = re.compile(rf".+_lap\d{{2,}}{re.escape(suffix)}{re.escape(PART_SUFFIX)}")
    try:
        parts = sorted(p for p in out_dir.iterdir() if pattern.fullmatch(p.name))
    except OSError:
        return []
    recovered = []
    for part in parts:
        with contextlib.suppress(OSError, UnicodeError, ValueError):
            final = _seal_unfinished(part, suffix, in_folders=in_folders)
            if final is not None:
                recovered.append(final)
    return recovered


def _seal_unfinished(part: Path, suffix: str, *, in_folders: bool) -> Path | None:
    """Write ``part`` as a lap that was cut short. ``None`` if there is nothing to keep."""
    meta = read_preamble(part).meta
    lines = part.read_text(encoding="utf-8").splitlines(keepends=True)
    at = next((i for i, line in enumerate(lines[:3]) if line.startswith("# meta")), None)
    if at is None or len(lines) < at + 2:
        return None
    # The capture died between two writes: the last row may be half a row.
    rows = [line for line in lines[at + 2 :] if line.endswith("\n") and line.strip()]
    if not rows:
        part.unlink()
        return None
    columns = lines[at + 1].strip().split(",")

    def value(row: str, column: str) -> str:
        return row.strip().split(",")[columns.index(column)] if column in columns else ""

    # What was not known yet when the file was opened is in its last row.
    meta["car"] = meta.get("car") or value(rows[-1], "car") or None
    meta["track"] = meta.get("track") or value(rows[-1], "ctx_track") or None
    final = part.with_name(part.name[: -len(PART_SUFFIX)])
    name = _PART_NAME.match(part.name) if in_folders else None
    if name is not None:
        tag = make_session_tag(meta["car"], meta["track"], timestamp=name["stint"])
        folder = lap_folder(part.parent, meta["car"], meta["track"], name["stint"])
        final = lap_file_path(folder, name["stem"], tag, int(name["lap"]), suffix)
    if final.exists():
        if _holds(final, rows):
            # An earlier recovery made the lap and could not remove this: it is a copy.
            part.unlink()
        return None
    if "complete" not in meta:  # otherwise only its name was missing
        ends = [value(row, "time_ms") for row in (rows[0], rows[-1])]
        meta |= {
            "kind": KIND_LAP,
            "samples": len(rows),
            "complete": False,
            "duration_s": span_seconds(*(round(float(end)) for end in ends)) if all(ends) else None,
            "created_utc": utc_now_text(),
        }
    lines[at] = reserved_meta_line(meta)
    final.parent.mkdir(parents=True, exist_ok=True)
    whole = final.with_name(final.name + ".tmp")
    try:
        # Moved onto itself the file stays as it is, and Windows refuses the
        # move while a capture is writing it: that lap is not ours to seal.
        os.replace(part, part)
        whole.write_text("".join([*lines[: at + 2], *rows]), encoding="utf-8", newline="")
        os.replace(whole, final)
    finally:
        whole.unlink(missing_ok=True)
    # Until the lap had its own name this was the only copy of it. If another
    # program holds it now, the next recovery finds the lap made and removes it.
    with contextlib.suppress(OSError):
        part.unlink()
    return final


def _holds(lap: Path, rows: list[str]) -> bool:
    """Whether the lap file ``lap`` has exactly ``rows`` as its data."""
    try:
        lines = lap.read_text(encoding="utf-8").splitlines(keepends=True)
    except (OSError, UnicodeError):
        return False
    at = next((i for i, line in enumerate(lines[:3]) if line.startswith("# meta")), None)
    return at is not None and lines[at + 2 :] == rows


def utc_now_text() -> str:
    """The time now, as written in ``created_utc``: ``2026-07-05T10:59:53Z``."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def reserved_meta_line(meta: Mapping[str, Any]) -> str:
    """The ``# meta`` line of ``meta`` padded to :data:`META_WIDTH` characters.

    The padding is spaces before the line break, which every reader of the
    preamble strips. In the (unexpected) case that the line is too long,
    the least important keys are left out until it fits.
    """
    values = dict(meta)
    text = format_meta_line(values)
    for key in _DROP_IF_TOO_LONG:
        if len(text) < META_WIDTH:
            break
        values.pop(key, None)
        text = format_meta_line(values)
    return text[: META_WIDTH - 1].ljust(META_WIDTH - 1) + "\n"


def span_seconds(first_time_ms: int | None, last_time_ms: int | None) -> float | None:
    """``duration_s`` of rows from ``first_time_ms`` to ``last_time_ms``."""
    if first_time_ms is None or last_time_ms is None or last_time_ms < first_time_ms:
        return None
    return round((last_time_ms - first_time_ms) / 1000.0, 3)


class StreamedCsv:
    """A telemetry CSV that is written a row at a time.

    ``schema_line`` and ``header_line`` are the first and the third line of
    the file, line breaks included (``schema_line`` may be empty for a file
    that has none). ``meta`` is what is known when the file is opened; give
    the final facts to :meth:`close`.
    """

    def __init__(
        self, path: Path, schema_line: str, header_line: str, meta: Mapping[str, Any]
    ) -> None:
        self.path = path
        self.rows = 0
        self._fp = path.open("w", newline="", encoding="utf-8")
        self._fp.write(schema_line)
        self._meta_at = self._fp.tell()
        self._fp.write(reserved_meta_line(meta))
        self._fp.write(header_line)

    def write(self, line: str) -> None:
        """Append one row (with its line ending)."""
        self._fp.write(line)
        self.rows += 1

    def flush(self) -> None:
        """Hand what was written so far to the operating system."""
        self._fp.flush()

    def close(self, meta: Mapping[str, Any] | None = None) -> None:
        """Close the file; with ``meta``, write the ``# meta`` line again first."""
        if self._fp.closed:
            return
        try:
            if meta is not None:
                self._fp.seek(self._meta_at)
                self._fp.write(reserved_meta_line(meta))
        finally:
            self._fp.close()


@dataclass(slots=True)
class _OpenLap:
    """A lap file in the making, and what its rows said about car and track."""

    file: StreamedCsv
    car: str | None
    track: str | None
    stint_started: str | None


class LapFileSet:
    """Writes one file per lap, a row at a time.

    ``session_tag`` goes into the file names
    (``<stem>[_<tag>]_lapNN<suffix>``). A live writer supplies a stint
    start time instead, so the name uses the same car and track as the
    lap's metadata, even if a different car is on track at sealing. ``schema_line`` and
    ``header_line`` are what every file starts with, around its ``# meta``
    line. ``include_incomplete`` says whether the pieces that are not
    complete laps get a file
    (:func:`~lfs_telemetry.telemetry.lap_slicer.lap_gets_file`).

    With ``in_folders`` a finished lap goes to the folder of its circuit, its
    car and its stint inside ``out_dir``
    (:func:`~lfs_telemetry.telemetry.lap_folders.lap_folder`), and ``out_dir``
    itself only holds the lap that is being driven.

    Set :attr:`car` and :attr:`track` to what the rows being written say;
    each lap file records in its ``# meta`` line the ones of its own rows.
    """

    def __init__(
        self,
        out_dir: Path,
        stem: str,
        *,
        suffix: str = ".csv",
        session_tag: str | Callable[[], str] = "",
        schema_line: str,
        header_line: str,
        include_incomplete: bool = False,
        in_folders: bool = False,
    ) -> None:
        self.out_dir = out_dir
        self.stem = stem
        self.suffix = suffix
        self.schema_line = schema_line
        self.header_line = header_line
        self.include_incomplete = include_incomplete
        self.in_folders = in_folders
        #: Car and track of the rows being written now, when known.
        self.car: str | None = None
        self.track: str | None = None
        self._session_tag = session_tag
        self._open: dict[int, _OpenLap] = {}
        #: ``(path, lap, rows)`` of every file written, in the order of sealing.
        self.written: list[tuple[Path, LapRecord, int]] = []

    @property
    def session_tag(self) -> str:
        if callable(self._session_tag):
            self._session_tag = self._session_tag()
        return self._session_tag

    def _part_path(self, lap_index: int, stint_started: str | None) -> Path:
        path = lap_file_path(self.out_dir, self.stem, stint_started or "", lap_index, self.suffix)
        return path.with_name(path.name + PART_SUFFIX)

    def _final_path(self, lap: _OpenLap, lap_index: int) -> Path:
        if not lap.stint_started:
            return lap_file_path(self.out_dir, self.stem, self.session_tag, lap_index, self.suffix)
        tag = make_session_tag(lap.car, lap.track, timestamp=lap.stint_started)
        if not self.in_folders:
            return lap_file_path(self.out_dir, self.stem, tag, lap_index, self.suffix)
        folder = lap_folder(self.out_dir, lap.car, lap.track, lap.stint_started)
        path = lap_file_path(folder, self.stem, tag, lap_index, self.suffix)
        number = 1
        while path.exists():  # another capture of the same car began in the same second
            number += 1
            path = folder.with_name(f"{folder.name} ({number})") / path.name
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def write(self, lap_index: int, line: str, *, stint_started: str | None = None) -> None:
        """Append ``line`` (a CSV row with its line ending) to lap ``lap_index``."""
        lap = self._open.get(lap_index)
        if lap is None:
            self.out_dir.mkdir(parents=True, exist_ok=True)
            meta = {"kind": KIND_LAP, "lap_index": lap_index, "car": self.car, "track": self.track}
            part = self._part_path(lap_index, stint_started)
            file = StreamedCsv(part, self.schema_line, self.header_line, meta)
            lap = self._open[lap_index] = _OpenLap(file, self.car, self.track, stint_started)
        else:
            if lap.car is None:
                lap.car = self.car
            if lap.track is None:
                lap.track = self.track
        lap.file.write(line)

    def flush(self) -> None:
        """Hand what was written so far to the operating system."""
        for lap in self._open.values():
            lap.file.flush()

    def seal(self, lap: LapRecord) -> Path | None:
        """``lap`` is final: give its file its name, or drop it.

        Returns the path of the file, or ``None`` when the lap gets none
        (not complete and not asked for, or without rows).
        """
        current = self._open.pop(lap.index, None)
        if current is None:
            return None
        if not lap_gets_file(lap, include_incomplete=self.include_incomplete):
            current.file.close()
            with contextlib.suppress(OSError):
                current.file.path.unlink()
            return None
        current.file.close(
            {
                "kind": KIND_LAP,
                "samples": current.file.rows,
                "car": current.car,
                "track": current.track,
                "lap_index": lap.index,
                "lap_time_ms": lap.lap_time_ms,
                "complete": lap.complete,
                "duration_s": span_seconds(lap.first_time_ms, lap.last_time_ms),
                "created_utc": utc_now_text(),
            }
        )
        path = self._final_path(current, lap.index)
        os.replace(current.file.path, path)
        self.written.append((path, lap, current.file.rows))
        return path

    def close(self, *, keep_parts: bool = False) -> None:
        """Close all unsealed laps, keeping temporary files on a writer failure."""
        with contextlib.ExitStack() as closing:
            for lap in self._open.values():
                closing.callback(lap.file.close)
        if not keep_parts:
            for lap in self._open.values():
                with contextlib.suppress(OSError):
                    lap.file.path.unlink()
        self._open.clear()
