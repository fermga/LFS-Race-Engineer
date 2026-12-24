"""Where the application's own data lives: inside the package.

The tables, pictures and documents the program needs at run time are
package data under ``lfs_telemetry/data``::

    data/racing_lines/   one table per track (``<TRACK>_racing.csv``)
    data/tracks/         one picture per environment (``<ENV>.webp``)
    data/config/         bundled settings (picture placement, an example
                         ``cars.json``)
    data/docs/           the user manual in each interface language
    data/fonts/          the overlay display font and its licence

They are found through :mod:`importlib.resources`, so the same code works
in a source checkout, in a wheel installed with pip and in the packaged
application, whatever the current directory is. Nothing here looks at
the current directory or at the folder of the executable.

Two kinds of data can also be supplied by the user, in the per-user data
folder (see :mod:`lfs_telemetry.user_dirs`), where an update does not
touch them: ``racing_lines/`` for the table of a track the program does
not ship, and ``tracks/`` for a picture. A user file wins over the
bundled one of the same name.

See :mod:`lfs_telemetry.lfs_paths` for optional track files supplied by
the user and :mod:`lfs_telemetry.user_dirs` for per-user state.
"""

from __future__ import annotations

import os
from importlib import resources
from pathlib import Path

from . import user_dirs
from .languages import AVAILABLE_LANGS, LANG_ENGLISH, LANG_SPANISH

__all__ = [
    "candidate_racing_lines_dirs",
    "candidate_track_image_dirs",
    "config_dir",
    "data_dir",
    "docs_dir",
    "manual_doc_path",
    "mod_database_path",
    "racing_lines_dir",
    "tracks_dir",
]


def data_dir() -> Path:
    """The ``data`` folder of the installed package."""
    return Path(str(resources.files("lfs_telemetry").joinpath("data")))


def racing_lines_dir() -> Path:
    """Bundled track tables (``<TRACK>_racing.csv``)."""
    return data_dir() / "racing_lines"


def tracks_dir() -> Path:
    """Bundled environment pictures (``<ENV>.webp``)."""
    return data_dir() / "tracks"


def config_dir() -> Path:
    """Bundled settings files."""
    return data_dir() / "config"


def docs_dir() -> Path:
    """Bundled user manual."""
    return data_dir() / "docs"


def candidate_racing_lines_dirs() -> list[Path]:
    """Folders searched for ``<TRACK>_racing.csv``: the user's, then ours."""
    return [user_dirs.data_dir() / "racing_lines", racing_lines_dir()]


def candidate_track_image_dirs() -> list[Path]:
    """Folders searched for ``<ENV>.<image>``: the user's, then ours."""
    return [user_dirs.data_dir() / "tracks", tracks_dir()]


def manual_doc_path(lang_code: str, *, spanish_code: str = LANG_SPANISH) -> Path | None:
    """The user manual in the interface language, else in English.

    Preserve the historic Spanish alias. Only known language codes can form a path.
    """
    requested = LANG_SPANISH if lang_code == spanish_code else lang_code
    for code in (requested, LANG_ENGLISH):
        if code not in AVAILABLE_LANGS:
            continue
        path = docs_dir() / f"MANUAL.{code}.md"
        if path.is_file():
            return path
    return None


def mod_database_path() -> Path:
    """Path of the optional mod-sizes catalogue (not shipped).

    ``$LFS_TELEMETRY_MOD_DB`` when set, else a file in the user data
    folder. It may not exist: callers handle that.
    """
    env = os.environ.get("LFS_TELEMETRY_MOD_DB")
    if env:
        return Path(env)
    return user_dirs.data_dir() / "mod_sizes.json"
