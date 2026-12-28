"""The preamble of a telemetry CSV: schema line and file metadata.

A file written by this project starts with comment lines, which every
reader skips, and then the column header::

    # lfs-telemetry telemetry schema=3
    # meta {"car":"XFG","kind":"lap","lap_index":1,"samples":10637,"track":"BL1"}
    time_ms,pos_x,pos_y,...

The first line says the file is ours and which column schema it has. The
optional ``# meta`` line is one JSON object with facts about the file that
would otherwise need reading all of it. :func:`read_preamble` reads only
the first few kilobytes, so listing a folder of captures costs the same
whatever the size of the files.

Keys of the ``# meta`` object. Every key is optional: a reader must work
without any of them (files written before the line existed have none) and
must ignore keys it does not know.

==============  =====  =====================================================
key             type   meaning
==============  =====  =====================================================
``kind``        str    ``"lap"`` one lap; ``"session"`` everything captured
                       in one run; ``"import"`` converted from another format
``samples``     int    number of data rows
``car``         str    LFS car code (``XFG``)
``track``       str    LFS track code (``BL1``)
``lap_index``   int    number of the lap in its session, the one in the
                       file name
``lap_time_ms`` int    lap time reported by LFS, when it reported one
``complete``    bool   the lap runs from one finish crossing to the next
``duration_s``  float  time covered by the rows
``created_utc`` str    ISO 8601 time the file was written
``source``      str    where the data came from when it was not captured:
                       ``raf`` for an import, ``synthetic`` for a generated lap
==============  =====  =====================================================

Session files only:

===================  ====  ================================================
key                  type  meaning
===================  ====  ================================================
``first_lap_index``  int   number of the lap the first row belongs to, when
                           the capture discarded its first laps: the file
                           then starts at a finish crossing. Absent: the
                           file starts where the capture did (lap 0)
===================  ====  ================================================

A file that is written while its data arrives (the session file of a
capture, a lap file in the making) reserves the ``# meta`` line, padded
with spaces to a fixed width, and writes it again when it is closed: if
the capture was killed, the line holds only what was known at the start
(no ``samples``, no ``duration_s``).

A writer that needs another key adds it to this table.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

__all__ = [
    "KINDS",
    "KIND_IMPORT",
    "KIND_LAP",
    "KIND_SESSION",
    "META_PREFIX",
    "SCHEMA_PREFIX",
    "Preamble",
    "format_meta_line",
    "parse_preamble",
    "read_preamble",
]

SCHEMA_PREFIX = "# lfs-telemetry telemetry schema="
META_PREFIX = "# meta "

KIND_LAP = "lap"
KIND_SESSION = "session"
KIND_IMPORT = "import"
#: What the ``kind`` of a file can say. Any other word is read as none.
KINDS = (KIND_LAP, KIND_SESSION, KIND_IMPORT)

#: How much of the file :func:`read_preamble` looks at.
_PREAMBLE_BYTES = 8192


@dataclass(frozen=True)
class Preamble:
    """What the comment lines at the top of a CSV say."""

    #: Value after ``schema=``, or ``None`` when the file is not ours (or
    #: predates the schema line).
    schema_version: str | None = None
    #: The ``# meta`` object; empty when the file has none.
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def is_ours(self) -> bool:
        return self.schema_version is not None


def _plain(value: Any) -> Any:
    """Turn numpy scalars and paths into JSON types."""
    item = getattr(value, "item", None)
    if callable(item):
        return item()
    if isinstance(value, Path):
        return str(value)
    raise TypeError(f"{type(value).__name__} cannot be stored in the CSV preamble")


def format_meta_line(meta: Mapping[str, Any]) -> str:
    """Return the ``# meta`` line (no line ending) for ``meta``.

    Entries whose value is ``None`` are left out. The result is plain ASCII
    on a single line whatever the values contain.
    """
    clean = {str(k): v for k, v in meta.items() if v is not None}
    text = json.dumps(
        clean, ensure_ascii=True, separators=(",", ":"), sort_keys=True, default=_plain
    )
    return META_PREFIX + text


def parse_preamble(text: str) -> Preamble:
    """Parse the leading comment lines of ``text``. Never raises."""
    schema: str | None = None
    meta: dict[str, Any] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if not line.startswith("#"):
            break
        if line.startswith(SCHEMA_PREFIX):
            schema = line[len(SCHEMA_PREFIX) :].strip() or None
        elif line.startswith(META_PREFIX):
            try:
                loaded = json.loads(line[len(META_PREFIX) :])
            except ValueError:
                continue
            if isinstance(loaded, dict):
                meta = loaded
    return Preamble(schema_version=schema, meta=meta)


def read_preamble(path: str | Path) -> Preamble:
    """Read the preamble of the file at ``path``.

    Only the start of the file is read. A file that is not ours, is binary
    or is in another encoding gives an empty :class:`Preamble`; only a file
    that cannot be opened raises (``OSError``).
    """
    with Path(path).open("rb") as fp:
        head = fp.read(_PREAMBLE_BYTES)
    # ``utf-8-sig`` drops the byte-order mark an editor or a spreadsheet
    # may have added; undecodable bytes must not raise.
    return parse_preamble(head.decode("utf-8-sig", errors="replace"))
