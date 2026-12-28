"""The folders laps are kept in: circuit, car and stint.

Studio puts what it records in folders that say what they hold::

    <workspace>/BL1/XFG/2026-12-26 10-15-30/stint_20261226-101530_XFG_BL1_lap01.csv

The circuit and the car go by the codes of LFS, and the last folder by the
moment the stint began. The capture puts each lap there as soon as it is
finished (:class:`~lfs_telemetry.telemetry.lap_files.LapFileSet`). What
earlier versions recorded, in one folder per capture, stays where it is until
the user asks for it: :func:`plan_tidy` says what would go where and
:func:`move_files` moves it.

Nothing here replaces a file, and a folder is only removed when it was made
by the application and nothing of the user is left in it.
"""

from __future__ import annotations

import contextlib
import errno
import os
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from .csv_meta import KIND_IMPORT
from .session_naming import safe_token, timestamp_tag, without_lap_index

if TYPE_CHECKING:
    from .catalog import CaptureInfo

# The start of a stint in the name of a file or a folder: 20261226-101530.
_STAMP = re.compile(r"(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)(\d\d)")
# The folder of a stint: "2026-12-26 10-15-30", and " (2)" if two began together.
_STINT_FOLDER = re.compile(r"\d{4}-\d\d-\d\d \d\d-\d\d-\d\d(?: \(\d+\))?")
# How the folder of the laps of a RAF ends, and the files a capture works with.
RAF_FOLDER = "_raf_laps"
STOP_FILE = ".stop"
LIVE_FILE = "live.json"
# The folder an earlier version made for a capture, a RAF or the overlay alone.
_CAPTURE_FOLDER = re.compile(rf".*_\d{{8}}-\d{{6}}(?:_\d+)?|.*{RAF_FOLDER}|_overlay")
# What it kept there for itself, besides the laps.
_WORK_FILE = re.compile(rf"{re.escape(STOP_FILE)}|{re.escape(LIVE_FILE)}(?:\..*\.tmp)?")
# What Windows does not take in the name of a folder.
_NOT_IN_A_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = re.compile(r"(?:con|prn|aux|nul|com\d|lpt\d)(?:\..*)?", re.IGNORECASE)


# ---------------------------------------------------------------------------
# Where a lap goes
# ---------------------------------------------------------------------------


def stint_folder_name(stint: str) -> str:
    """``20261226-101530`` as ``2026-12-26 10-15-30``; any other name as it is."""
    match = _STAMP.fullmatch(stint)
    if match is None:
        return stint.strip(" .") or safe_token(None)
    year, month, day, hour, minute, second = match.groups()
    return f"{year}-{month}-{day} {hour}-{minute}-{second}"


def lap_folder(root: Path, car: str | None, track: str | None, stint: str) -> Path:
    """The folder in the workspace ``root`` for a lap of ``car`` on ``track``.

    ``stint`` is the start of its stint as the names of files carry it
    (``20261226-101530``), or the name of what it was imported from. When the
    workspace is already the folder of that circuit, or of that car on it,
    those levels are not repeated inside.
    """
    levels = [safe_token(track), safe_token(car)]
    above = root.parent if _STINT_FOLDER.fullmatch(root.name) else root
    if [part.casefold() for part in above.parts[-2:]] == [name.casefold() for name in levels]:
        levels = []
    elif above.name.casefold() == levels[0].casefold():
        del levels[0]
    return root.joinpath(*levels, stint_folder_name(stint))


def raf_folder(root: Path, raf: Path) -> Path:
    """The folder in the workspace ``root`` for the lap of the RAF file ``raf``.

    It goes by the car and the circuit in its header, and by its name in
    place of a stint. Raises what reading the header raises.
    """
    from .raf import parse_raf_header

    with raf.open("rb") as fp:
        header = parse_raf_header(fp.read(1024))
    return lap_folder(root, header.car, header.short_track_name or header.track, raf.stem)


def workspace_of(capture: Path) -> Path:
    """The workspace of a capture file, as far as its folders tell.

    For a lap in the folders of its circuit, its car and its stint it is the
    folder that holds the circuits. For any other file it is its own folder.
    """
    car = capture.parent.parent
    track = car.parent
    named = capture.stem.split("_")
    if car.name and track.name and car.name in named and track.name in named:
        return track.parent
    return capture.parent


def is_folder_name(name: str) -> bool:
    """Whether Windows takes ``name`` for a folder, exactly as it is written."""
    return bool(name) and not (
        _NOT_IN_A_NAME.search(name)
        or name != name.strip()
        or name.endswith(".")
        or _RESERVED.fullmatch(name)
    )


def rename_folder(folder: Path, name: str, files: Iterable[Path]) -> dict[Path, Path]:
    """Call ``folder`` ``name``, and say where those of ``files`` inside it are now."""
    target = folder.with_name(name)
    if target.exists() and not target.samefile(folder):
        raise FileExistsError(errno.EEXIST, os.strerror(errno.EEXIST), str(target))
    folder.rename(target)
    return {file: target / file.relative_to(folder) for file in files if folder in file.parents}


def folders_in(root: Path) -> list[Path]:
    """Every folder inside ``root``, each one after the folder that holds it."""
    found = []
    for here, names, _files in os.walk(root):
        names[:] = sorted((n for n in names if not n.startswith(".")), key=str.casefold)
        found += [Path(here, name) for name in names]
    return found


# ---------------------------------------------------------------------------
# Putting captures of earlier versions in their folders
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FolderMove:
    """Captures that are together now and belong in the same folder."""

    source: Path
    target: Path
    files: tuple[Path, ...]
    #: ``source`` was made by the application, or is the workspace itself: a
    #: folder with a name of the user's own may be there for a reason.
    ours: bool

    def moves(self) -> list[tuple[Path, Path]]:
        """``(file now, file then)``, for :func:`move_files`."""
        return [(file, self.target / file.name) for file in self.files]


@dataclass(frozen=True)
class TidyPlan:
    """What :func:`plan_tidy` found in a workspace."""

    moves: list[FolderMove]
    #: Captures that do not say their car or their circuit: they stay.
    unknown: list[Path]
    #: Folders earlier versions left behind with nothing recorded in them.
    leftovers: list[Path]


def _stamp_in(name: str) -> str | None:
    """The last start of a stint written in ``name``, if there is one."""
    found = list(_STAMP.finditer(name))
    return found[-1].group() if found else None


def _began(capture: CaptureInfo) -> float:
    """When the first row of ``capture`` was recorded, by the clock of its file."""
    ended = capture.mtime if capture.is_session or capture.created is None else capture.created
    return ended - (capture.duration_s or 0.0)


def _stints(captures: Iterable[CaptureInfo]) -> dict[Path, str]:
    """The stint of each capture: when it began, or what it was imported from."""
    series: dict[tuple[Path, str], list[CaptureInfo]] = {}
    for info in captures:
        series.setdefault((info.path.parent, without_lap_index(info.path.stem)), []).append(info)
    out: dict[Path, str] = {}
    for (folder, name), members in series.items():
        if members[0].kind == KIND_IMPORT:
            stint = folder.name.removesuffix(RAF_FOLDER)
            stint = name if stint == folder.name else stint
        else:
            began = datetime.fromtimestamp(min(map(_began, members)))
            stint = _stamp_in(name) or _stamp_in(folder.name) or timestamp_tag(began)
        out.update((info.path, stint) for info in members)
    # The file of a whole run goes with the laps cut from it.
    for (folder, name), members in series.items():
        for run in (info for info in members if info.is_session):
            laps = [
                out[lap.path]
                for (where, stem), (lap, *_) in series.items()
                if where == folder
                and stem.startswith(f"{name}_")
                and (lap.car, lap.track) == (run.car, run.track)
            ]
            out[run.path] = min(laps, default=out[run.path])
    return out


def plan_tidy(root: Path, captures: Iterable[CaptureInfo]) -> TidyPlan:
    """What it takes to have ``captures`` in the folders of their circuit and car.

    ``captures`` are the records of the catalog for the workspace ``root``.
    One that is anywhere inside the folder of its car on its circuit is where it
    should be, whatever the folder it is in is called.
    """
    known = [info for info in captures if not info.pending]
    unknown = [info.path for info in known if not info.car or not info.track]
    known = [info for info in known if info.car and info.track]
    stints = _stints(known)
    groups: dict[tuple[Path, Path], list[Path]] = {}
    for info in known:
        target = lap_folder(root, info.car, info.track, stints[info.path])
        if target.parent not in info.path.parents:
            groups.setdefault((info.path.parent, target), []).append(info.path)
    return TidyPlan(
        moves=[
            FolderMove(source, target, tuple(files), ours=source == root or _is_ours(source))
            for (source, target), files in sorted(groups.items())
        ],
        unknown=unknown,
        leftovers=[folder for folder in _folders(root) if _is_ours(folder) and _is_spent(folder)],
    )


def _folders(root: Path) -> list[Path]:
    try:
        return sorted(entry for entry in root.iterdir() if entry.is_dir())
    except OSError:
        return []


def _is_ours(folder: Path) -> bool:
    """The application made this folder, now or in an earlier version."""
    return bool(_STINT_FOLDER.fullmatch(folder.name) or _CAPTURE_FOLDER.fullmatch(folder.name))


def _is_spent(folder: Path) -> bool:
    """There is nothing in ``folder`` but what a capture kept there for itself."""
    try:
        return all(e.is_file() and _WORK_FILE.fullmatch(e.name) for e in os.scandir(folder))
    except OSError:
        return False


# ---------------------------------------------------------------------------
# Moving
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MoveResult:
    """What :func:`move_files` did."""

    #: Where each file went.
    moved: dict[Path, Path] = field(default_factory=dict)
    #: The files that stayed, and why.
    failed: dict[Path, OSError] = field(default_factory=dict)


def move_files(root: Path, moves: Iterable[tuple[Path, Path]]) -> MoveResult:
    """Move each ``(source, target)`` file inside the workspace ``root``.

    The folder of a target is made if it is missing. A file that is already at
    the target stays, and so does the one that was to be moved there. The
    folders of the application that end up empty are removed.
    """
    result = MoveResult()
    for source, target in moves:
        if source == target:
            continue
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                raise FileExistsError(errno.EEXIST, os.strerror(errno.EEXIST), str(target))
            source.rename(target)
        except OSError as exc:
            result.failed[source] = exc
        else:
            result.moved[source] = target
    for folder in {source.parent for source in result.moved}:
        remove_spent(root, folder)
    return result


def remove_spent(root: Path, folder: Path) -> bool:
    """Remove ``folder``, and the car and the circuit it leaves empty, if it is ours.

    It goes only when the application made it and nothing recorded is left in
    it. The workspace ``root`` always stays.
    """
    if root not in folder.parents or not _is_ours(folder) or not _is_spent(folder):
        return False
    with contextlib.suppress(OSError):
        for entry in os.scandir(folder):
            os.unlink(entry.path)
        folder.rmdir()
        above = [p for p in folder.parents if root in p.parents]
        for empty in above[:2] if _STINT_FOLDER.fullmatch(folder.name) else []:
            empty.rmdir()  # refused, and that is the end of it, while it holds anything
    return not folder.exists()


__all__ = [
    "FolderMove",
    "MoveResult",
    "TidyPlan",
    "folders_in",
    "is_folder_name",
    "lap_folder",
    "move_files",
    "plan_tidy",
    "raf_folder",
    "remove_spent",
    "rename_folder",
    "stint_folder_name",
    "workspace_of",
]
