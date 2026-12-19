"""Where LFS Race Engineer keeps per-user state: one folder.

Everything the application writes for a user lives under one directory::

    <data dir>/
        settings.ini           window layout, LFS folder, language, overlay options
        cache/                 lap cache (disposable, rebuilt on demand)
        workbooks/             user workbooks (*.json)
        cars.json              car calibration store
        track_overlays.json    track-image calibration
        logs/                  rotating log files

``<data dir>`` is ``%LOCALAPPDATA%\\LFS Race Engineer`` on Windows,
``~/Library/Application Support/LFS Race Engineer`` on macOS and
``$XDG_DATA_HOME/lfs-race-engineer`` elsewhere. When the environment
variable ``LFS_RACE_ENGINEER_HOME`` is set, it *is* the data dir: the
test-suite points it at a temporary folder so a run can never touch the
real profile, and it doubles as a portable mode.

Captures are the user's documents, not application state: they default to
``Documents\\LFS Race Engineer`` (see :func:`default_captures_dir`).

Earlier versions spread this state over the registry and four folders
with three different names; :func:`migrate_legacy_files` moves it here.

This module is deliberately Qt-free so the telemetry core and the CLI can
use it.
"""

from __future__ import annotations

import contextlib
import logging
import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)

#: The one product name shown to the user.
APP_NAME = "LFS Race Engineer"

#: Environment variable that relocates every piece of per-user state.
ENV_HOME = "LFS_RACE_ENGINEER_HOME"

_POSIX_DIRNAME = "lfs-race-engineer"


def home_override() -> Path | None:
    """Return the folder named by :data:`ENV_HOME`, or ``None`` if unset.

    The variable is read on every call, so changing it (as the tests do,
    once per test) takes effect immediately.
    """
    raw = os.environ.get(ENV_HOME, "").strip()
    if not raw:
        return None
    return Path(raw).expanduser()


def data_dir() -> Path:
    """The single per-user folder of the application (not created here)."""
    override = home_override()
    if override is not None:
        return override
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA")
        root = Path(base) if base else Path.home() / "AppData" / "Local"
        return root / APP_NAME
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME
    xdg = os.environ.get("XDG_DATA_HOME")
    return (Path(xdg) if xdg else Path.home() / ".local" / "share") / _POSIX_DIRNAME


def settings_path() -> Path:
    """INI file holding every application setting."""
    return data_dir() / "settings.ini"


def cache_dir() -> Path:
    """Lap cache folder, created on demand."""
    path = data_dir() / "cache"
    path.mkdir(parents=True, exist_ok=True)
    return path


def workbooks_dir() -> Path:
    """Folder of the user's saved workbooks."""
    return data_dir() / "workbooks"


def cars_json_path() -> Path:
    """Car calibration store written by ``lfs-telemetry calibrate``."""
    return data_dir() / "cars.json"


def overlay_config_path() -> Path:
    """Per-environment track-image calibration saved from the map dock."""
    return data_dir() / "track_overlays.json"


def logs_dir() -> Path:
    """Folder of the rotating log files, created on demand."""
    path = data_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def documents_dir() -> Path:
    """The user's Documents folder (the real one, even when redirected)."""
    if sys.platform.startswith("win"):
        with contextlib.suppress(Exception):
            import ctypes
            from ctypes import wintypes

            class _GUID(ctypes.Structure):
                _fields_ = (
                    ("Data1", wintypes.DWORD),
                    ("Data2", wintypes.WORD),
                    ("Data3", wintypes.WORD),
                    ("Data4", ctypes.c_ubyte * 8),
                )

            # FOLDERID_Documents {FDD39AD0-238F-46AF-ADB4-6C85480369C7}
            folder_id = _GUID(
                0xFDD39AD0,
                0x238F,
                0x46AF,
                (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7),
            )
            out = ctypes.c_wchar_p()
            shell32 = ctypes.windll.shell32
            if (
                shell32.SHGetKnownFolderPath(ctypes.byref(folder_id), 0, None, ctypes.byref(out))
                == 0
            ):
                value = out.value
                ctypes.windll.ole32.CoTaskMemFree(out)
                if value:
                    return Path(value)
    return Path.home() / "Documents"


def default_captures_dir() -> Path:
    """Where captures go when the user has not chosen a workspace yet."""
    override = home_override()
    if override is not None:
        return override / "captures"
    return documents_dir() / APP_NAME


def setups_dir() -> Path:
    """Where the set-ups the application proposes are offered to be saved.

    Beside the captures, in the user's documents: never in the folder of
    the game. Not created here; whoever saves there makes it.
    """
    override = home_override()
    if override is not None:
        return override / "setups"
    return documents_dir() / APP_NAME / "setups"


# ---------------------------------------------------------------------------
# Migration from the pre-0.6 layout
# ---------------------------------------------------------------------------


@dataclass
class MigrationReport:
    """What :func:`migrate_legacy_files` did, for the log and for tests."""

    moved: list[tuple[Path, Path]] = field(default_factory=list)
    removed: list[Path] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return bool(self.moved or self.removed)


def _legacy_roots() -> dict[str, Path]:
    """Folders used by versions up to 0.5.x, by role."""
    home = Path.home()
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA")
        local = Path(base) if base else home / "AppData" / "Local"
        return {
            "viewer": local / "lfs-telemetry-viewer",
            "workbooks": local / "LFS-Race-Engineer" / "LFS Telemetry Studio" / "workbooks",
            "home": home / ".lfs-telemetry",
        }
    if sys.platform == "darwin":
        return {
            "viewer": home / "Library" / "Application Support" / "lfs-telemetry-viewer",
            "viewer_cache": home / "Library" / "Caches" / "lfs-telemetry-viewer",
            "workbooks": home
            / "Library"
            / "Preferences"
            / "LFS-Race-Engineer"
            / "LFS Telemetry Studio"
            / "workbooks",
            "home": home / ".lfs-telemetry",
        }
    config = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
    cache = Path(os.environ.get("XDG_CACHE_HOME") or home / ".cache")
    return {
        "viewer": config / "lfs-telemetry-viewer",
        "viewer_cache": cache / "lfs-telemetry-viewer",
        "workbooks": config / "LFS-Race-Engineer" / "LFS Telemetry Studio" / "workbooks",
        "home": home / ".lfs-telemetry",
    }


def _move_file(src: Path, dst: Path, report: MigrationReport) -> None:
    """Move *src* to *dst* unless *dst* already exists (never overwrite)."""
    if not src.is_file() or dst.exists():
        return
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        report.moved.append((src, dst))
    except OSError as exc:
        report.errors.append(f"{src} -> {dst}: {exc}")


def _remove_dir_if_empty(path: Path) -> None:
    with contextlib.suppress(OSError):
        if path.is_dir() and not any(path.iterdir()):
            path.rmdir()


def migrate_legacy_files(
    *,
    legacy: dict[str, Path] | None = None,
    target: Path | None = None,
) -> MigrationReport:
    """Move files of the pre-0.6 layout into :func:`data_dir`.

    Idempotent and conservative: a file is moved only when its new
    location does not exist yet, nothing is ever overwritten, and the old
    lap cache (disposable, up to gigabytes) is deleted instead of moved.
    Does nothing when :data:`ENV_HOME` is set, unless *legacy* and
    *target* are passed explicitly (tests).
    """
    report = MigrationReport()
    if legacy is None or target is None:
        if home_override() is not None:
            return report
        legacy = _legacy_roots() if legacy is None else legacy
        target = data_dir() if target is None else target

    viewer = legacy.get("viewer")
    if viewer is not None:
        _move_file(viewer / "track_overlays.json", target / "track_overlays.json", report)
    home_store = legacy.get("home")
    if home_store is not None:
        _move_file(home_store / "cars.json", target / "cars.json", report)
        _remove_dir_if_empty(home_store)
    old_workbooks = legacy.get("workbooks")
    if old_workbooks is not None and old_workbooks.is_dir():
        for src in sorted(old_workbooks.glob("*.json")):
            _move_file(src, target / "workbooks" / src.name, report)
        _remove_dir_if_empty(old_workbooks)
        _remove_dir_if_empty(old_workbooks.parent)
        _remove_dir_if_empty(old_workbooks.parent.parent)

    # The old cache is rebuilt from the CSVs on demand; moving gigabytes of
    # pickles in an outdated format would only waste the user's disk.
    for key in ("viewer", "viewer_cache"):
        root = legacy.get(key)
        if root is None:
            continue
        old_cache = root / "cache" if key == "viewer" else root
        if old_cache.is_dir():
            try:
                shutil.rmtree(old_cache)
                report.removed.append(old_cache)
            except OSError as exc:
                report.errors.append(f"remove {old_cache}: {exc}")
        _remove_dir_if_empty(root)

    for src, dst in report.moved:
        logger.info("migrated %s -> %s", src, dst)
    for path in report.removed:
        logger.info("removed legacy cache %s", path)
    for err in report.errors:
        logger.warning("legacy migration: %s", err)
    return report
