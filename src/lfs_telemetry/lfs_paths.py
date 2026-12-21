"""Application preferences and user-provided track data."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from . import user_dirs

if TYPE_CHECKING:
    from PySide6.QtCore import QSettings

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

_KEY_MIGRATED = "migration/from_registry_done"
KEY_LAST_WORKSPACE = "workspace/last"


def smx_dir() -> Path:
    """User-provided track geometry, separate from the game."""
    return user_dirs.data_dir() / "smx"


def knw_dir() -> Path:
    """User-provided AI paths, separate from the game."""
    return user_dirs.data_dir() / "knw"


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
