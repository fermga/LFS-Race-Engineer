"""Centralised filename-safe naming helpers for capture sessions.

Two places name the files of a capture:

* the capture itself tags its per-lap files with
  ``YYYYMMDD-HHMMSS_CAR_TRACK`` (:func:`session_tag`): the time it began
  and the car and track it learnt from the telemetry;
* :mod:`lfs_telemetry.app.capture_runner` builds the session folder name
  ``{stem}_{YYYYMMDD-HHMMSS}`` before the capture starts.

Both turn free-form text into something safe to use as a path component
with :func:`safe_token`, so the CLI, the Studio runner and the tests agree
on the rules.
"""

from __future__ import annotations

from datetime import datetime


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
    moment the capture began); otherwise it is taken from ``now``.
    """
    return f"{timestamp or timestamp_tag(now)}_{safe_token(car)}_{safe_token(track)}"
