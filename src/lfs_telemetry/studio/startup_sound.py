"""The short sound Studio plays on Windows when it opens."""

from __future__ import annotations

import logging
import sys

from ..app_paths import data_dir
from ..lfs_paths import settings, settings_bool

if sys.platform == "win32":
    import winsound
else:
    winsound = None

_KEY = "studio/startup_sound"
_LOG = logging.getLogger(__name__)


def enabled() -> bool:
    return settings_bool(settings().value(_KEY), True)


def set_enabled(checked: bool) -> None:
    settings().setValue(_KEY, checked)


def play() -> None:
    """Return at once and never substitute a Windows alert sound."""
    if winsound is None or not enabled():
        return
    try:
        path = data_dir() / "branding" / "startup.wav"
        flags = winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT
        winsound.PlaySound(str(path), flags | winsound.SND_NOSTOP)
    except (OSError, RuntimeError):
        _LOG.debug("Cannot play the startup sound", exc_info=True)
