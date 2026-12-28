"""Capture catalog for the workspace browser: what each file is, cheaply.

Listing a folder must not cost what loading its captures costs. For each
file the catalog needs a :class:`CaptureInfo` (lap or session, car,
track, lap time, length...), and it gets it from the cheapest source
that has it:

1. **The index.** Everything the catalog has worked out is remembered in
   ``capture_index.json`` under the user's cache folder
   (:func:`lfs_telemetry.user_dirs.cache_dir`), keyed by path, modification
   time and size. A file that has not changed costs one ``stat``.
2. **The preamble.** A capture written by a current version starts with a
   ``# meta`` line (:mod:`lfs_telemetry.telemetry.csv_meta`) that says all
   of it; only the first kilobytes of the file are read.
3. **The samples.** A file without that line (every capture written before
   it existed) is read: a few columns of it, on which
   :attr:`LapTelemetry.facts <lfs_telemetry.telemetry.lap.LapTelemetry.facts>`
   tells a lap from a session, takes the lap time LFS reported and
   measures the lap on the track ruler. This costs about 40 ms for a
   two-minute lap, so it is kept away from interactive code.

Two entry points follow from that:

* :func:`scan_captures` never goes beyond step 2. It returns what is
  known now and the list of files that still need step 3; it is safe on a
  GUI thread.
* :func:`index_captures` does step 3 for those files and stores the
  result. It belongs in a worker thread.

:func:`discover_captures` and :func:`inspect_capture` do both in one
call, for scripts and tests.
"""

from __future__ import annotations

import json
import logging
import os
import re
import stat as stat_module
import threading
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypeVar

from .. import user_dirs
from .csv_meta import KIND_IMPORT, KIND_LAP, KIND_SESSION, Preamble, read_preamble
from .lap_position import RULER_COLUMN, TRAVELLED_COLUMN

if TYPE_CHECKING:
    import pandas as pd

logger = logging.getLogger(__name__)

_T = TypeVar("_T")

#: Columns of a capture that say what it is; the only ones step 3 parses.
_TEXT_COLUMNS: tuple[str, ...] = ("car", "ctx_track")
_SCAN_COLUMNS: frozenset[str] = frozenset(
    (
        "time_ms",
        RULER_COLUMN,
        TRAVELLED_COLUMN,
        "speed_ms",
        "vel_x",
        "vel_y",
        "vel_z",
        "ctx_view_lap_count",
        "ctx_view_last_lap_ms",
        *_TEXT_COLUMNS,
    )
)

_KINDS = (KIND_LAP, KIND_SESSION, KIND_IMPORT)
_LAP_SUFFIX = re.compile(r"_lap\d+$", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class CaptureInfo:
    """One capture file's quick metadata.

    ``lap_time_s`` is the time of the lap (the one LFS reported when the
    file has it, see ``lap_time_official``) and is ``None`` for a session
    and for a lap that is not complete. ``distance_m`` is the length of
    the lap on the track ruler; for a session, of everything driven.
    """

    path: Path
    schema_version: str | None
    car: str | None
    track: str | None
    samples: int
    lap_time_s: float | None
    distance_m: float | None
    file_size_bytes: int
    mtime: float  # POSIX timestamp (file modification time)
    #: ``"lap"``, ``"session"`` or ``"import"`` (see ``csv_meta``).
    kind: str = KIND_LAP
    #: Number of the lap in its session, the one in the file name.
    lap_index: int | None = None
    #: The file holds the lap from the finish line to the next crossing.
    complete: bool = True
    #: The lap starts from the grid.
    race_start: bool = False
    #: ``lap_time_s`` is the time LFS reported, not one measured in the file.
    lap_time_official: bool = False
    #: Time the rows cover.
    duration_s: float | None = None
    #: Whole laps in the file (1 for a lap).
    laps: int = 1
    #: Session clock of the first row; orders the laps of one session.
    start_time_ms: float | None = None
    #: When the capture was written (POSIX); the file's mtime if unknown.
    created: float | None = None
    #: Listed, but not read yet: only the file facts are filled in.
    pending: bool = False

    @property
    def is_session(self) -> bool:
        return self.kind == KIND_SESSION

    @property
    def counts_as_lap(self) -> bool:
        """A whole lap: the kind of file averages and trends are made of."""
        return not self.pending and not self.is_session and self.complete

    def as_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["path"] = str(self.path)
        return d


@dataclass(frozen=True)
class CatalogScan:
    """Result of :func:`scan_captures`.

    ``captures`` is everything that can be listed now, in path order:
    complete records for the files the index or their preamble describe,
    placeholders (``pending=True``) for the captures that still have to
    be read. ``pending`` are the files to hand to :func:`index_captures`:
    those placeholders, plus files that may or may not be captures at all.
    """

    captures: list[CaptureInfo]
    pending: list[Path]


# ---------------------------------------------------------------------------
# The index on disk
# ---------------------------------------------------------------------------

_INDEX_FILE = "capture_index.json"
# Bump when the stored facts, or the way they are worked out, change: the
# entries of another version are discarded.
_INDEX_VERSION = 2
# Entries not seen for the longest are dropped beyond this many.
_INDEX_MAX_ENTRIES = 5000
# An entry's "last seen" is refreshed when older than this (seconds), so
# that plain listings do not rewrite the file every time.
_SEEN_GRANULARITY_S = 86_400.0

_INFO_FIELDS = tuple(f.name for f in fields(CaptureInfo))


def _key(path: Path) -> str:
    return os.path.normcase(os.path.abspath(path))


class _CaptureIndex:
    """What the catalog knows about files, in memory and in one JSON file."""

    def __init__(self, file: Path) -> None:
        self.file = file
        self._lock = threading.RLock()
        self._save_lock = threading.Lock()  # one writer of the file at a time
        self._entries: dict[str, dict[str, Any]] = {}
        self._dirty = False
        self._load()

    def _load(self) -> None:
        try:
            payload = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(payload, dict) or payload.get("version") != _INDEX_VERSION:
            return
        entries = payload.get("entries")
        if isinstance(entries, dict):
            self._entries = {k: v for k, v in entries.items() if isinstance(v, dict)}

    def lookup(self, path: Path, st: os.stat_result) -> tuple[bool, CaptureInfo | None]:
        """``(known, info)``; ``info`` is ``None`` for a file known not to be a capture."""
        key = _key(path)
        with self._lock:
            entry = self._entries.get(key)
            if (
                entry is None
                or entry.get("mtime_ns") != st.st_mtime_ns
                or entry.get("size") != st.st_size
            ):
                return False, None
            now = time.time()
            if now - float(entry.get("seen", 0.0)) > _SEEN_GRANULARITY_S:
                entry["seen"] = now
                self._dirty = True
            stored = entry.get("info")
        if not isinstance(stored, dict):
            return True, None
        try:
            values = {name: stored[name] for name in _INFO_FIELDS if name in stored}
            values["path"] = path
            return True, CaptureInfo(**values)
        except (TypeError, ValueError):
            return False, None

    def store(self, path: Path, st: os.stat_result, info: CaptureInfo | None) -> None:
        """Remember ``info`` (``None``: not a capture) for this version of the file."""
        entry: dict[str, Any] = {
            "mtime_ns": st.st_mtime_ns,
            "size": st.st_size,
            "seen": time.time(),
            "info": None,
        }
        if info is not None:
            stored = info.as_dict()
            stored.pop("pending", None)
            entry["info"] = stored
        with self._lock:
            self._entries[_key(path)] = entry
            self._dirty = True

    def move(self, moved: Mapping[Path, Path]) -> None:
        """Give what is known of each file to the path it has now."""
        with self._lock:
            for source, target in moved.items():
                entry = self._entries.pop(_key(source), None)
                if entry is not None:
                    self._entries[_key(target)] = entry
                    self._dirty = True

    def save(self) -> None:
        """Write the index if it changed. Best effort: failing only costs time later."""
        with self._save_lock:
            self._save()

    def _save(self) -> None:
        with self._lock:
            if not self._dirty:
                return
            if len(self._entries) > _INDEX_MAX_ENTRIES:
                oldest = sorted(self._entries, key=lambda k: self._entries[k].get("seen", 0.0))
                for key in oldest[: len(self._entries) - _INDEX_MAX_ENTRIES]:
                    del self._entries[key]
            payload = json.dumps(
                {"version": _INDEX_VERSION, "entries": self._entries}, separators=(",", ":")
            )
            self._dirty = False
        # ``.part``, not ``.tmp``: the lap cache next door sweeps ``*.tmp``.
        temp = self.file.with_name(self.file.name + ".part")
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            temp.write_text(payload, encoding="utf-8")
            os.replace(temp, self.file)
        except OSError as exc:
            logger.info("could not save the capture index (%s)", exc)
            with self._lock:
                self._dirty = True

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self._dirty = True


_index_lock = threading.Lock()
_index_instance: _CaptureIndex | None = None


def _index() -> _CaptureIndex:
    """The index of the current user folder (it moves with ``LFS_RACE_ENGINEER_HOME``)."""
    global _index_instance
    file = user_dirs.cache_dir() / _INDEX_FILE
    with _index_lock:
        if _index_instance is None or _index_instance.file != file:
            _index_instance = _CaptureIndex(file)
        return _index_instance


def flush_index() -> None:
    """Write pending changes of the index to disk."""
    _index().save()


def clear_index() -> None:
    """Forget everything the catalog has worked out (it will read the files again)."""
    index = _index()
    index.clear()
    index.save()


def relocate(moved: Mapping[Path, Path]) -> None:
    """Files were moved (``{old path: new path}``): do not read them again for that."""
    index = _index()
    index.move(moved)
    index.save()


# ---------------------------------------------------------------------------
# One file
# ---------------------------------------------------------------------------


def _stat(path: Path) -> os.stat_result | None:
    """``stat`` of a regular file, ``None`` for anything else."""
    try:
        st = path.stat()
    except OSError:
        return None
    return st if stat_module.S_ISREG(st.st_mode) else None


def _number(value: Any) -> float | None:
    """A JSON number as a positive finite float, else ``None``."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if number == number and 0.0 < number < float("inf") else None


def _text(value: Any) -> str | None:
    return value.strip() or None if isinstance(value, str) else None


#: A lap that LFS timed this much longer than its rows was launched from the
#: grid, s. From the green light to the line there were 2.5 to 4.2 s in twelve
#: real starts, and the other laps differ by 0.15 s at most.
_LAUNCH_S = 1.0


def _from_preamble(path: Path, st: os.stat_result, preamble: Preamble) -> CaptureInfo | None:
    """The record of a file whose ``# meta`` line describes it, else ``None``."""
    meta = preamble.meta
    if not preamble.is_ours or not meta:
        return None
    from .lap import _parse_utc, lap_index_from_name  # local import: lap.py is the heavy one

    declared_kind = meta.get("kind")
    kind: str = declared_kind if declared_kind in _KINDS else KIND_LAP
    session = kind == KIND_SESSION
    declared_index = meta.get("lap_index")
    lap_index = (
        int(declared_index)
        if isinstance(declared_index, int) and not isinstance(declared_index, bool)
        else lap_index_from_name(path)
    )
    complete = False if session else meta.get("complete") is not False
    duration = _number(meta.get("duration_s"))
    lap_time_ms = None if session else _number(meta.get("lap_time_ms"))
    lap_time = None
    if lap_time_ms is not None:
        lap_time = lap_time_ms / 1000.0
    elif complete and not session:
        lap_time = duration
    track = _text(meta.get("track"))
    samples = meta.get("samples")
    # LFS times the first lap of a race from the green light, and its file
    # starts at the line.
    before_the_line = 0.0
    if complete and lap_time_ms is not None and duration is not None:
        before_the_line = lap_time_ms / 1000.0 - duration
    return CaptureInfo(
        path=path,
        schema_version=preamble.schema_version,
        car=_text(meta.get("car")),
        track=track,
        samples=int(samples) if isinstance(samples, int) and not isinstance(samples, bool) else 0,
        lap_time_s=lap_time,
        # The preamble does not carry a distance: a whole lap is as long
        # as its track.
        distance_m=_track_length(track) if complete and not session else None,
        file_size_bytes=st.st_size,
        mtime=st.st_mtime,
        kind=kind,
        lap_index=lap_index,
        complete=complete,
        race_start=before_the_line > _LAUNCH_S,
        lap_time_official=lap_time_ms is not None,
        duration_s=duration,
        created=_parse_utc(meta.get("created_utc")) or st.st_mtime,
    )


def _track_length(track: str | None) -> float | None:
    """Ruler length of a track from its table, when it is a known circuit."""
    if not track:
        return None
    from .track.loader import cached_track_geometry

    geometry = cached_track_geometry(track.upper())
    if geometry is None or not geometry.closed or not geometry.lap_length_m > 0.0:
        return None
    return float(geometry.lap_length_m)


def _read_scan_columns(path: Path) -> pd.DataFrame | None:
    """The scan columns of the capture at ``path``, text columns as text.

    ``None`` when the file is not a capture (no ``time_ms`` column, not a
    table, another encoding). The ``#`` lines of the preamble are skipped.
    """
    import pandas as pd  # local import: listing captures should start fast

    try:
        frame = pd.read_csv(
            path,
            comment="#",
            encoding="utf-8-sig",
            usecols=lambda name: name in _SCAN_COLUMNS,
            dtype=dict.fromkeys(_TEXT_COLUMNS, str),
        )
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        # A CSV that is not ours (another tool's export, another encoding,
        # an empty file) is skipped, never allowed to break the scan.
        logger.info("skipping %s: not a readable capture (%s)", path, exc)
        return None
    if "time_ms" not in frame.columns:
        return None
    return frame


def _from_content(path: Path, st: os.stat_result, preamble: Preamble) -> CaptureInfo | None:
    """The record of a file that has to be read (step 3 of the module docstring)."""
    frame = _read_scan_columns(path)
    if frame is None:
        return None
    from .lap import LAP_TIME_OFFICIAL, LapTelemetry  # local import: lap.py is the heavy one
    from .observables import CarSpec

    lap = LapTelemetry(raw=frame, car=CarSpec(), source_path=path, meta=dict(preamble.meta))
    facts = lap.facts
    return CaptureInfo(
        path=path,
        schema_version=preamble.schema_version,
        car=facts.car,
        track=facts.track,
        samples=facts.samples,
        lap_time_s=facts.lap_time_s,
        distance_m=facts.distance_m,
        file_size_bytes=st.st_size,
        mtime=st.st_mtime,
        kind=facts.kind,
        lap_index=facts.lap_index,
        complete=facts.complete,
        race_start=facts.is_race_start,
        lap_time_official=facts.lap_time_source == LAP_TIME_OFFICIAL,
        duration_s=facts.duration_s,
        laps=facts.laps,
        start_time_ms=facts.start_time_ms,
        created=lap.written_at or st.st_mtime,
    )


def _placeholder(path: Path, st: os.stat_result, preamble: Preamble) -> CaptureInfo:
    """A row for a capture that has not been read yet."""
    from .lap import lap_index_from_name

    return CaptureInfo(
        path=path,
        schema_version=preamble.schema_version,
        car=None,
        track=None,
        samples=0,
        lap_time_s=None,
        distance_m=None,
        file_size_bytes=st.st_size,
        mtime=st.st_mtime,
        lap_index=lap_index_from_name(path),
        created=st.st_mtime,
        pending=True,
    )


@dataclass(frozen=True)
class _Peek:
    """Steps 1 and 2 for one file."""

    info: CaptureInfo | None  # record, placeholder, or None (not a capture / not listed yet)
    needs_reading: bool
    st: os.stat_result | None = None
    preamble: Preamble | None = None


def _peek(path: Path, index: _CaptureIndex) -> _Peek:
    """What the index or the preamble say about ``path``, without reading it."""
    st = _stat(path)
    if st is None:
        return _Peek(None, False)
    known, info = index.lookup(path, st)
    if known:
        return _Peek(info, False)
    try:
        preamble = read_preamble(path)
    except OSError:
        return _Peek(None, False)
    info = _from_preamble(path, st, preamble)
    if info is not None:
        index.store(path, st, info)
        return _Peek(info, False)
    # Ours but written before the meta line existed: list it now, read it
    # later. Without even the schema line it may not be a capture at all.
    placeholder = _placeholder(path, st, preamble) if preamble.is_ours else None
    return _Peek(placeholder, True, st, preamble)


def _inspect(path: Path, index: _CaptureIndex) -> CaptureInfo | None:
    peek = _peek(path, index)
    if not peek.needs_reading or peek.st is None or peek.preamble is None:
        return peek.info
    try:
        info = _from_content(path, peek.st, peek.preamble)
    except OSError:
        return None
    except Exception:
        # One odd file must not stop a folder from being listed.
        logger.exception("could not inspect %s", path)
        info = None
    index.store(path, peek.st, info)
    return info


def inspect_capture(path: str | Path) -> CaptureInfo | None:
    """Everything the catalog says about ``path``, reading as little as it can.

    Returns ``None`` if the file is unreadable or lacks the minimum
    columns to qualify as a lfs-telemetry capture (``time_ms`` is required).

    A file that is in the index, or that describes itself in its preamble,
    is not read. Any other one is (a few columns of it): call this from a
    worker thread, or use :func:`scan_captures` and :func:`index_captures`.
    The result is remembered; :func:`flush_index` writes it to disk.
    """
    return _inspect(Path(path), _index())


# ---------------------------------------------------------------------------
# A folder
# ---------------------------------------------------------------------------


def _candidates(directory: Path, pattern: str, recursive: bool) -> list[Path]:
    glob = directory.rglob if recursive else directory.glob
    try:
        return sorted(glob(pattern))
    except OSError:
        return []


def scan_captures(
    directory: str | Path,
    pattern: str = "*.csv",
    *,
    recursive: bool = False,
) -> CatalogScan:
    """List ``directory`` without reading any capture beyond its preamble.

    Cheap enough for a GUI thread: an unchanged file costs one ``stat``,
    a new one the first kilobytes of the file. See :class:`CatalogScan`
    for what comes back; pass its ``pending`` to :func:`index_captures`.
    """
    index = _index()
    captures: list[CaptureInfo] = []
    pending: list[Path] = []
    for path in _candidates(Path(directory), pattern, recursive):
        peek = _peek(path, index)
        if peek.info is not None:
            captures.append(peek.info)
        if peek.needs_reading:
            pending.append(path)
    index.save()
    return CatalogScan(captures=captures, pending=pending)


def index_captures(
    paths: Iterable[str | Path],
    *,
    on_result: Callable[[Path, CaptureInfo | None], None] | None = None,
    should_stop: Callable[[], bool] | None = None,
) -> list[CaptureInfo]:
    """Read the captures ``paths`` and store what they are in the index.

    This is the slow step (it parses each file): run it in a worker
    thread. ``on_result(path, info)`` is called after each file, with
    ``None`` for a file that turned out not to be a capture;
    ``should_stop()`` is asked before each file and ends the run early.
    Returns the records of the captures read.
    """
    index = _index()
    out: list[CaptureInfo] = []
    last_save = time.monotonic()
    try:
        for raw in paths:
            if should_stop is not None and should_stop():
                break
            path = Path(raw)
            info = _inspect(path, index)
            if info is not None:
                out.append(info)
            if on_result is not None:
                on_result(path, info)
            if time.monotonic() - last_save > 5.0:
                index.save()
                last_save = time.monotonic()
    finally:
        index.save()
    return out


def discover_captures(
    directory: str | Path,
    pattern: str = "*.csv",
    *,
    recursive: bool = False,
) -> list[CaptureInfo]:
    """Scan ``directory`` and return a list of :class:`CaptureInfo`.

    Files that fail to parse as LFS-Telemetry captures are skipped silently
    (they may be foreign CSVs that happened to match ``pattern``). Reads
    the captures the index does not know yet: for interactive code use
    :func:`scan_captures` and :func:`index_captures` instead.
    """
    scan = scan_captures(directory, pattern, recursive=recursive)
    read = {info.path: info for info in index_captures(scan.pending)}
    known = {info.path: info for info in scan.captures if not info.pending}
    known.update(read)
    return [known[path] for path in sorted(known)]


# ---------------------------------------------------------------------------
# Chronological order
# ---------------------------------------------------------------------------


def _natural(text: str) -> tuple[tuple[int, int | str], ...]:
    """Sort key that reads the digits in a name as numbers (lap 2 before lap 10)."""
    return tuple(
        (0, int(part)) if part.isdigit() else (1, part.lower())
        for part in re.split(r"(\d+)", text)
        if part
    )


def chronological(
    items: Sequence[_T],
    describe: Callable[[_T], tuple[Path | None, float | None, float | None, int | None]],
) -> list[_T]:
    """``items`` in the order they were captured.

    ``describe(item)`` returns ``(path, written, start_time_ms, lap_index)``,
    any of which may be ``None``. Files are grouped by session (folder and
    name without its ``_lapNN`` ending); sessions go by the time their
    first file was written, and the laps of a session by the session
    clock of their first sample, else by lap number, else by name. Items
    that cannot be told apart keep the order they came in.
    """
    described = [describe(item) for item in items]
    groups: dict[tuple[str, str], list[int]] = {}
    for position, entry in enumerate(described):
        path = entry[0]
        if path is None:
            group = ("", "")
        else:
            group = (os.path.normcase(str(path.parent)), _LAP_SUFFIX.sub("", path.stem).lower())
        groups.setdefault(group, []).append(position)

    def group_order(item: tuple[tuple[str, str], list[int]]) -> tuple[Any, ...]:
        group, members = item
        written = [w for m in members if (w := described[m][1]) is not None]
        first = min(written) if written else None
        return (first is None, first or 0.0, _natural(group[0]), _natural(group[1]), members[0])

    def within_group(members: list[int]) -> list[int]:
        starts = [described[m][2] for m in members]
        numbers = [described[m][3] for m in members]
        keys: list[Any]
        if all(s is not None for s in starts):
            keys = list(starts)
        elif all(n is not None for n in numbers):
            keys = list(numbers)
        else:
            keys = [_natural(p.name) if (p := described[m][0]) is not None else () for m in members]
        return [m for _key_, m in sorted(zip(keys, members, strict=True))]

    order: list[int] = []
    for _group, members in sorted(groups.items(), key=group_order):
        order.extend(within_group(members))
    return [items[position] for position in order]


def sort_captures(captures: Sequence[CaptureInfo]) -> list[CaptureInfo]:
    """``captures`` in the order they were recorded (see :func:`chronological`)."""
    return chronological(
        captures, lambda info: (info.path, info.created, info.start_time_ms, info.lap_index)
    )


def captures_to_dataframe(items: Iterable[CaptureInfo]):
    """Render a list of :class:`CaptureInfo` as a ``pandas.DataFrame``.

    Imported lazily so :mod:`pandas` is not required just for the scan.
    """
    import pandas as pd  # local import keeps catalog dependency-light

    return pd.DataFrame([i.as_dict() for i in items])


__all__ = [
    "CaptureInfo",
    "CatalogScan",
    "captures_to_dataframe",
    "chronological",
    "clear_index",
    "discover_captures",
    "flush_index",
    "index_captures",
    "inspect_capture",
    "relocate",
    "scan_captures",
    "sort_captures",
]
