"""Optional Studio startup sound and shared asynchronous WAV playback."""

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


def play() -> bool:
    return enabled() and play_clip("startup.wav")


def play_clip(filename: str) -> bool:
    """Keep the UI responsive and never substitute a Windows alert sound."""
    if winsound is None:
        return False
    try:
        path = data_dir() / "branding" / filename
        flags = winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT
        winsound.PlaySound(str(path), flags | winsound.SND_NOSTOP)
    except (OSError, RuntimeError):
        _LOG.debug("Cannot play %s", filename, exc_info=True)
        return False
    return True


def stop() -> None:
    if winsound is not None:
        try:
            winsound.PlaySound(None, 0)
        except (OSError, RuntimeError):
            _LOG.debug("Startup sound already unavailable", exc_info=True)
