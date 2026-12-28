"""Centralised filename-safe naming helpers for capture sessions.

Two places name the files of a capture:

* the capture itself tags its per-lap files with
  ``YYYYMMDD-HHMMSS_CAR_TRACK`` (:func:`session_tag`): the start of the
  stint and the car and track recorded in that lap;
* :mod:`lfs_telemetry.app.capture_runner` builds the session folder name
  ``{stem}_{YYYYMMDD-HHMMSS}`` before the capture starts.

Both turn free-form text into something safe to use as a path component
with :func:`safe_token`, so the CLI, the Studio runner and the tests agree
on the rules.

The name of a lap file ends in ``_lapNN``: two digits up to lap 99, as
many as it takes from lap 100 on (``_lap07``, ``_lap123``).
:func:`lap_index_of` reads the number back and :func:`without_lap_index`
gives what the laps of one capture share; nothing else should parse the
name by hand.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

# At the end of the name, before the extension or extensions it has.
_LAP_INDEX = re.compile(r"_lap(\d+)(?=(?:\.[a-z0-9]+)*$)", re.IGNORECASE)


def safe_token(value: str | None, *, extra_allowed: str = "") -> str:
    """Return ``value`` with everything outside ``[A-Za-z0-9]`` (plus
    any character listed in ``extra_allowed``) replaced by ``_``.

    Empty/blank input yields ``"unknown"``. The result has leading and
    trailing underscores stripped so consecutive substitutions don't
    leave dangling separators.
    """
    if not value:
        return "unknown"
    allowed = set(extra_allowed)
    cleaned = "".join(c if (c.isalnum() or c in allowed) else "_" for c in str(value))
    return cleaned.strip("_") or "unknown"


def lap_index_of(name: str | Path | None) -> int | None:
    """The lap number in the name of a lap file, or ``None`` if it has none.

    ``stint_20260705-105953_XFG_BL1_lap01.csv`` gives 1,
    ``stint_lap123.csv`` 123, and so does the temporary name of either
    (``....csv.part``). A session file (``stint.csv``) gives ``None``.
    """
    match = _LAP_INDEX.search(Path(name).name) if name is not None else None
    return int(match[1]) if match else None


def without_lap_index(name: str) -> str:
    """``name`` without its ``_lapNN``: the same for every lap of a capture."""
    return _LAP_INDEX.sub("", name)


def timestamp_tag(now: datetime | None = None) -> str:
    """``YYYYMMDD-HHMMSS`` for the current (or supplied) wall-clock."""
    return (now or datetime.now()).strftime("%Y%m%d-%H%M%S")


def session_tag(
    car: str | None,
    track: str | None,
    *,
    timestamp: str | None = None,
    now: datetime | None = None,
) -> str:
    """``YYYYMMDD-HHMMSS_CAR_TRACK``; a missing car or track is ``unknown``.

    ``timestamp`` is the time part when the caller already has it (the
    moment the stint began); otherwise it is taken from ``now``.
    """
    return f"{timestamp or timestamp_tag(now)}_{safe_token(car)}_{safe_token(track)}"
