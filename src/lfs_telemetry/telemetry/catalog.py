"""Fast capture catalog for the workspace browser.

Scans a directory of CSV captures and returns lightweight metadata
records. The MoTeC-style app uses this to populate its left-pane file
list.

For each file the scan reads the preamble and the handful of columns the
record is made of (time, lap position, car, track), not the whole table.
Where the car is on the lap comes from the project's lap axis
(:mod:`lfs_telemetry.telemetry.lap_position`), the same one the charts
and the lap comparison use.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .csv_meta import read_preamble
from .lap_position import RULER_COLUMN, TRAVELLED_COLUMN

if TYPE_CHECKING:
    import pandas as pd

logger = logging.getLogger(__name__)

#: Columns of a capture that say what it is; the only ones the scan parses.
_TEXT_COLUMNS: tuple[str, ...] = ("car", "ctx_track")
_SCAN_COLUMNS: frozenset[str] = frozenset(
    ("time_ms", RULER_COLUMN, TRAVELLED_COLUMN, *_TEXT_COLUMNS)
)


@dataclass(frozen=True, slots=True)
class CaptureInfo:
    """One capture file's quick metadata."""

    path: Path
    schema_version: str | None
    car: str | None
    track: str | None
    samples: int
    lap_time_s: float | None
    distance_m: float | None
    file_size_bytes: int
    mtime: float  # POSIX timestamp (file modification time)

    def as_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["path"] = str(self.path)
        return d


def discover_captures(
    directory: str | Path,
    pattern: str = "*.csv",
    *,
    recursive: bool = False,
) -> list[CaptureInfo]:
    """Scan ``directory`` and return a list of :class:`CaptureInfo`.

    Files that fail to parse as LFS-Telemetry captures are skipped silently
    (they may be foreign CSVs that happened to match ``pattern``).
    """
    directory = Path(directory)
    glob = directory.rglob if recursive else directory.glob
    out: list[CaptureInfo] = []
    for path in sorted(glob(pattern)):
        if not path.is_file():
            continue
        info = inspect_capture(path)
        if info is not None:
            out.append(info)
    return out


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


def _first_text(frame: pd.DataFrame, column: str) -> str | None:
    if column not in frame.columns:
        return None
    values = frame[column].dropna().astype(str).str.strip()
    values = values[values != ""]
    return str(values.iloc[0]) if not values.empty else None


def inspect_capture(path: str | Path) -> CaptureInfo | None:
    """Read enough of ``path`` to fill a :class:`CaptureInfo`.

    Returns ``None`` if the file is unreadable or lacks the minimum
    columns to qualify as a lfs-telemetry capture (``time_ms`` is required).

    ``distance_m`` is the length of the lap on the track ruler, taken from
    the lap axis; it does not depend on where the file was cut nor on the
    line driven. Results are memoized by ``(path, mtime, size)`` so
    repeated workspace refreshes are essentially free for unchanged files.
    """
    path = Path(path)
    try:
        stat = path.stat()
    except OSError:
        return None

    cache_key = (str(path), stat.st_mtime_ns, stat.st_size)
    cached = _INSPECT_CACHE.get(cache_key)
    if cached is not None:
        return cached

    try:
        schema = read_preamble(path).schema_version
    except OSError:
        return None
    frame = _read_scan_columns(path)
    if frame is None:
        return None

    lap_time_s: float | None = None
    distance_m: float | None = None
    if len(frame):
        import pandas as pd

        from .lap import LapTelemetry  # local import: lap.py is the heavy one
        from .observables import CarSpec

        stamps = pd.to_numeric(frame["time_ms"], errors="coerce").dropna()
        if not stamps.empty:
            lap_time_s = float(stamps.iloc[-1] - stamps.iloc[0]) / 1000.0
        span = LapTelemetry(raw=frame, car=CarSpec()).lap_span
        if span is not None:
            distance_m = float(span[1] - span[0])

    info = CaptureInfo(
        path=path,
        schema_version=schema,
        car=_first_text(frame, "car"),
        track=_first_text(frame, "ctx_track"),
        samples=len(frame),
        lap_time_s=lap_time_s,
        distance_m=distance_m,
        file_size_bytes=stat.st_size,
        mtime=stat.st_mtime,
    )
    _INSPECT_CACHE[cache_key] = info
    return info


# Memoize by (path, mtime_ns, size) so unchanged files skip all I/O on
# subsequent ``Reload`` clicks.
_INSPECT_CACHE: dict[tuple[str, int, int], CaptureInfo] = {}


def captures_to_dataframe(items: Iterable[CaptureInfo]):
    """Render a list of :class:`CaptureInfo` as a ``pandas.DataFrame``.

    Imported lazily so :mod:`pandas` is not required just for the scan.
    """
    import pandas as pd  # local import keeps catalog dependency-light

    return pd.DataFrame([i.as_dict() for i in items])
