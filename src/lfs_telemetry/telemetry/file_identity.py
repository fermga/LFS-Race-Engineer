"""Which file a path names, and whether it has changed since it was read.

Whatever is kept per file (the laps in memory, the index of the captures,
the parsed tracks and meshes) goes by these two answers.
"""

from __future__ import annotations

import os
from pathlib import Path

__all__ = ["file_key", "file_stamp"]


def file_key(path: str | Path) -> str:
    """The same text for every spelling of the path of one file (the system's rules of case)."""
    return os.path.normcase(os.path.abspath(path))


def file_stamp(path: str | Path | None) -> tuple[int, int] | None:
    """When *path* was written, and its size: another stamp means that it has changed.

    ``None`` without a path, or if the file is not there.
    """
    if path is None:
        return None
    try:
        found = os.stat(path)
    except OSError:
        return None
    return found.st_mtime_ns, found.st_size
