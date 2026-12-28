"""How Windows knows the game: the title of its window and the name of its program."""

from __future__ import annotations

import ntpath
import os

#: Title of the main window of LFS (seen with 0.8D).
LFS_WINDOW_TITLE = "Live for Speed"


def is_lfs_exe(path: str | os.PathLike[str]) -> bool:
    """Whether *path* is the program of the game, going by its name."""
    return ntpath.basename(path).lower() == "lfs.exe"
