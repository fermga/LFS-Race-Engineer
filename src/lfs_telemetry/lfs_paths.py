"""Single source of truth for the user's LFS install folder.

Stores the chosen path in ``QSettings`` under ``lfs/install_dir`` so the
configure-LFS dialog, the bin importer and the live telemetry pipeline
all agree on which folder to read/write.

The module also knows how to probe sensible defaults so the user rarely
has to type a path by hand: it consults the previously saved value, the
Windows registry key LFS itself writes (``HKCU\\Software\\Live for
Speed``) and a hand-picked list of common install locations. LFS is
distributed only from lfs.net, so no Steam library lookup is needed.

GUI-aware helpers (:func:`ask_for_lfs_dir`, :func:`require_lfs_dir`)
import PySide6 lazily so this module remains importable in headless
test environments where Qt is available but no display is attached.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

from . import user_dirs
from .lfs_config import is_valid_lfs_dir as _is_valid_lfs_dir
from .lfs_config import lfs_data_dir

if TYPE_CHECKING:  # pragma: no cover - typing only
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QWidget

# QSettings coordinates -----------------------------------------------------
# Public constants — single source of truth for the whole app. The
# Studio QApplication factory and the MainWindow about-box both
# import these from here instead of redefining them locally.

# Settings now live in ``settings.ini`` in the user data folder; these are
# the registry coordinates used up to 0.5.x, kept for the one-time
# migration (see ``migrate_legacy_settings``).
QSETTINGS_ORG = "LFS-Race-Engineer"
QSETTINGS_APP = "LFS Telemetry Studio"
QSETTINGS_DOMAIN = "lfs-race-engineer.local"
LEGACY_QSETTINGS_ORGS = (QSETTINGS_ORG, "TNFR-LFS")

KEY_LFS_DIR = "lfs/install_dir"
_KEY_LFS_DIR = KEY_LFS_DIR
_KEY_MIGRATED = "migration/from_registry_done"
KEY_LAST_WORKSPACE = "workspace/last"

#: Where LFS installs itself unless told otherwise. It is the first place
#: probed, and the install the track parsers read when given no folder.
#: This is the only place the path is written.
DEFAULT_LFS_DIR = Path(r"C:\LFS")

# Hand-picked locations to probe when nothing is saved yet.
_STATIC_CANDIDATES: tuple[Path, ...] = (
    DEFAULT_LFS_DIR,
    Path(r"C:\Program Files\LFS"),
    Path(r"C:\Program Files (x86)\LFS"),
    Path(r"D:\LFS"),
    Path(r"D:\Games\LFS"),
    Path(r"C:\Games\LFS"),
)

# ---------------------------------------------------------------------------
# Validation (re-exported so callers only need this module)
# ---------------------------------------------------------------------------


def is_valid_lfs_dir(path: Path | None) -> bool:
    """True if *path* looks like an LFS install (has LFS.exe or cfg.txt)."""
    if path is None:
        return False
    return _is_valid_lfs_dir(Path(path))


# ---------------------------------------------------------------------------
# Persistent store
# ---------------------------------------------------------------------------


def _settings() -> QSettings:
    """Build the application settings object (see :func:`settings`)."""
    # Imported here so the telemetry core and the CLI can use this module
    # on an install without the ``studio`` extra.
    from PySide6.QtCore import QSettings

    path = user_dirs.settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    return QSettings(str(path), QSettings.Format.IniFormat)


def settings() -> QSettings:
    """Return the application settings: the one provider for the whole app.

    They live in ``settings.ini`` inside the user data folder
    (:func:`lfs_telemetry.user_dirs.data_dir`), next to everything else the
    application keeps for a user. No module builds its own ``QSettings``:
    ``QSettings(org, app)`` always means the Windows registry and cannot
    be redirected, which is how tests used to write into the real one.
    """
    return _settings()


def settings_bool(raw: object, default: bool) -> bool:
    """A boolean as it comes back from the settings file.

    An INI file stores text: ``true`` is read back as the string
    ``"true"``. A missing value (``None``) is *default*.
    """
    if raw is None:
        return default
    if isinstance(raw, bool):
        return raw
    return str(raw).strip().lower() in {"1", "true", "yes", "on"}


def settings_float(raw: object, default: float) -> float:
    """A number as it comes back from the settings file (text in an INI file).

    *default* for a missing value and for one that is not a number.
    """
    if isinstance(raw, int | float | str):
        try:
            return float(raw)
        except ValueError:
            return default
    return default


def settings_int(raw: object, default: int) -> int:
    """A whole number as it comes back from the settings file; see :func:`settings_float`."""
    if isinstance(raw, int | float | str):
        try:
            return int(raw)
        except (ValueError, OverflowError):
            return default
    return default


def migrate_legacy_settings(legacy: list[QSettings] | None = None) -> list[str]:
    """Copy settings of versions up to 0.5.x from the registry, once.

    Those versions kept their settings under
    ``HKCU\\Software\\LFS-Race-Engineer\\LFS Telemetry Studio`` (and, before
    the project was renamed, under ``TNFR-LFS``). Values that the new
    ``settings.ini`` does not have yet are copied, then the old keys are
    removed so the state lives in one place. Returns the keys copied.

    Does nothing in portable/test mode (``LFS_RACE_ENGINEER_HOME`` set)
    unless *legacy* stores are passed explicitly, which the tests do.
    """
    explicit = legacy is not None
    if not explicit and user_dirs.home_override() is not None:
        return []
    from PySide6.QtCore import QSettings

    new = _settings()
    if new.contains(_KEY_MIGRATED):
        return []
    if legacy is None:
        legacy = [QSettings(org, QSETTINGS_APP) for org in LEGACY_QSETTINGS_ORGS]
    copied: list[str] = []
    for old in legacy:
        for key in old.allKeys():
            if not new.contains(key):
                new.setValue(key, old.value(key))
                copied.append(key)
        old.clear()
        old.sync()
    if not explicit:
        for org in LEGACY_QSETTINGS_ORGS:
            _remove_empty_registry_key(org)
    new.setValue(_KEY_MIGRATED, True)
    new.sync()
    return copied


def _remove_empty_registry_key(org: str) -> None:
    """Delete ``HKCU\\Software\\<org>`` once it holds no values (Windows)."""
    try:
        import winreg
    except ImportError:  # not Windows: QSettings used ini files, nothing to do
        return
    for sub in (f"Software\\{org}\\{QSETTINGS_APP}", f"Software\\{org}"):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub) as key:
                n_subkeys, n_values, _ = winreg.QueryInfoKey(key)
            if n_subkeys == 0 and n_values == 0:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, sub)
        except OSError:
            continue


def get_lfs_dir() -> Path | None:
    """Return the saved LFS install dir if it is still valid, else ``None``.

    On a core-only install (no ``studio`` extra, hence no PySide6) there
    are no saved settings to read: the answer is ``None`` and callers
    fall back to auto-detection.
    """
    try:
        raw = _settings().value(_KEY_LFS_DIR, "", type=str)
    except ImportError:
        return None
    if not raw:
        return None
    candidate = Path(str(raw))
    return candidate if is_valid_lfs_dir(candidate) else None


def set_lfs_dir(path: Path) -> None:
    """Persist *path* as the user's LFS install folder."""
    _settings().setValue(_KEY_LFS_DIR, str(Path(path)))
    _static_autodetect_candidates.cache_clear()


# ---------------------------------------------------------------------------
# Auto-detection
# ---------------------------------------------------------------------------


def _registry_lfs_dir() -> Path | None:
    """Look up the LFS install path via ``HKCU\\Software\\Live for Speed``.

    LFS itself writes its install folder there. Returns ``None`` on any
    failure, on non-Windows hosts, or if the path no longer looks like a
    valid LFS install.
    """
    if os.name != "nt":
        return None
    try:
        import winreg
    except ImportError:  # pragma: no cover - non-Windows
        return None
    candidate_names = (
        "Install Folder",
        "InstallFolder",
        "InstallPath",
        "Path",
    )
    candidate_subkeys = (
        r"Software\Live for Speed",
        r"Software\LFS",
    )
    for subkey in candidate_subkeys:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey) as key:
                for name in candidate_names:
                    try:
                        value, _ = winreg.QueryValueEx(key, name)
                    except OSError:
                        continue
                    candidate = Path(str(value))
                    if is_valid_lfs_dir(candidate):
                        return candidate
        except OSError:
            continue
    return None


def autodetect_candidates() -> list[Path]:
    """Return likely LFS install dirs in priority order (validated only).

    The order is: saved value, Windows registry, hand-picked common
    locations. Duplicates are dropped after ``resolve()``; non-existing
    entries are skipped.

    The registry/static probes are cached because they touch the
    filesystem; the cache is cleared whenever :func:`set_lfs_dir` is
    called (the saved value is *not* cached because it can change
    independently via QSettings).
    """
    out: list[Path] = []
    seen: set[Path] = set()

    def push(path: Path | None) -> None:
        if path is None or not is_valid_lfs_dir(path):
            return
        try:
            resolved = path.resolve()
        except OSError:
            return
        if resolved in seen:
            return
        seen.add(resolved)
        out.append(path)

    push(get_lfs_dir())
    for candidate in _static_autodetect_candidates():
        push(candidate)
    return out


@lru_cache(maxsize=1)
def _static_autodetect_candidates() -> tuple[Path, ...]:
    """Cached registry + ``_STATIC_CANDIDATES`` probes.

    Pure-filesystem lookup, no QSettings. Returns the raw candidate
    list (not validated); :func:`autodetect_candidates` filters with
    :func:`is_valid_lfs_dir`. The cache survives the process lifetime
    unless explicitly cleared.
    """
    out: list[Path] = []
    reg = _registry_lfs_dir()
    if reg is not None:
        out.append(reg)
    out.extend(_STATIC_CANDIDATES)
    return tuple(out)


def autodetect_lfs_dir() -> Path | None:
    """Return the first valid candidate or ``None`` if nothing is found."""
    cands = autodetect_candidates()
    return cands[0] if cands else None


# ---------------------------------------------------------------------------
# Path helpers (thin wrappers so callers stop importing lfs_config)
# ---------------------------------------------------------------------------


def lfs_exe(lfs_dir: Path) -> Path:
    """Path to ``<lfs>/LFS.exe`` (may not exist on disk)."""
    return Path(lfs_dir) / "LFS.exe"


def data_dir(lfs_dir: Path) -> Path:
    """Path to ``<lfs>/data`` (may not exist on disk)."""
    return lfs_data_dir(Path(lfs_dir))


def smx_dir(lfs_dir: Path | None = None) -> Path:
    """``<lfs>/data/smx``: the PTH paths, SMX meshes and PIN bounds of the tracks.

    Without *lfs_dir* it is the one of :data:`DEFAULT_LFS_DIR`.
    """
    return data_dir(DEFAULT_LFS_DIR if lfs_dir is None else lfs_dir) / "smx"


def knw_dir(lfs_dir: Path | None = None) -> Path:
    """``<lfs>/data/knw``: what the AI knows of each track and car."""
    return data_dir(DEFAULT_LFS_DIR if lfs_dir is None else lfs_dir) / "knw"


# ---------------------------------------------------------------------------
# GUI helpers (lazy Qt imports happen at call time inside ask_for_lfs_dir)
# ---------------------------------------------------------------------------


def ask_for_lfs_dir(
    parent: QWidget | None = None,
    *,
    initial: Path | None = None,
    persist: bool = True,
) -> Path | None:
    """Open a directory picker and validate the choice.

    Returns the chosen folder when the user picked a valid LFS install,
    otherwise ``None`` (cancel or invalid). When *persist* is true the
    selection is written to QSettings via :func:`set_lfs_dir`.
    """
    from PySide6.QtWidgets import QFileDialog, QMessageBox  # local import

    start = str(initial) if initial else str(Path.home())
    chosen = QFileDialog.getExistingDirectory(
        parent,
        "Select your LFS install folder",
        start,
    )
    if not chosen:
        return None
    path = Path(chosen)
    if not is_valid_lfs_dir(path):
        QMessageBox.warning(
            parent,
            "LFS folder",
            f"{path}\n\nDoes not look like an LFS install folder (no LFS.exe or cfg.txt found).",
        )
        return None
    if persist:
        set_lfs_dir(path)
    return path


def require_lfs_dir(
    parent: QWidget | None = None,
    *,
    allow_autodetect: bool = True,
) -> Path | None:
    """Return a valid LFS install dir, prompting the user if necessary.

    Resolution order:
      1. Previously saved value (if still valid).
      2. Auto-detected default (if *allow_autodetect* is true).
         This is also persisted on success.
      3. Interactive directory picker.
    """
    saved = get_lfs_dir()
    if saved is not None:
        return saved
    if allow_autodetect:
        guess = autodetect_lfs_dir()
        if guess is not None:
            set_lfs_dir(guess)
            return guess
    return ask_for_lfs_dir(parent)


__all__ = [
    "ask_for_lfs_dir",
    "autodetect_candidates",
    "autodetect_lfs_dir",
    "data_dir",
    "get_lfs_dir",
    "is_valid_lfs_dir",
    "knw_dir",
    "lfs_exe",
    "require_lfs_dir",
    "set_lfs_dir",
    "settings",
    "settings_bool",
    "settings_float",
    "settings_int",
    "smx_dir",
]
