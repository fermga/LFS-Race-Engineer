"""The VR mode LFS is configured for, read from ``cfg.txt`` only when it changes.

The VR status of the Live tab is refreshed every second and a half while
the mirror is on, on the GUI thread. It used to look for the LFS folder
(settings, registry, six candidate paths) and parse the whole ``cfg.txt``
each time. LFS rewrites that file when it exits, not while it runs, so
the answer is remembered by the file's modification time and size: a
refresh costs one ``stat``.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from ...lfs_config import cfg_path_for, read_lfs_vr_mode
from ...lfs_paths import autodetect_lfs_dir, get_lfs_dir

VrMode = tuple[str, int]
"""``(backend, vr_system)`` as returned by :func:`read_lfs_vr_mode`."""


def _find_lfs_dir() -> Path | None:
    return get_lfs_dir() or autodetect_lfs_dir()


class LfsVrModeReader:
    """Answers "is LFS set to a VR headset?" without re-reading ``cfg.txt``.

    Parameters
    ----------
    locate:
        Returns the LFS folder (default: the configured one, else the
        auto-detected one). Asked once, and again after :meth:`forget`
        or when ``cfg.txt`` cannot be found where it was.
    parse:
        Reads the VR mode from a folder's ``cfg.txt`` (default:
        :func:`lfs_telemetry.lfs_config.read_lfs_vr_mode`).
    """

    def __init__(
        self,
        locate: Callable[[], Path | None] = _find_lfs_dir,
        parse: Callable[[Path], VrMode | None] = read_lfs_vr_mode,
    ) -> None:
        self._locate = locate
        self._parse = parse
        self._located = False
        self._lfs_dir: Path | None = None
        self._key: tuple[str, int, int] | None = None
        self._mode: VrMode | None = None
        #: Times the folder was looked for and ``cfg.txt`` parsed (tests).
        self.locates = 0
        self.parses = 0

    def forget(self) -> None:
        """Look for the LFS folder again on the next :meth:`read`."""
        self._located = False
        self._key = None

    def read(self) -> tuple[bool, VrMode | None]:
        """``(cfg.txt found, VR mode)``; the mode is ``None`` for a flat screen."""
        if not self._located:
            self._located = True
            self.locates += 1
            try:
                self._lfs_dir = self._locate()
            except Exception:
                self._lfs_dir = None
        if self._lfs_dir is None:
            return (False, None)
        cfg = cfg_path_for(self._lfs_dir)
        try:
            st = cfg.stat()
        except OSError:
            # Gone, or LFS was moved: look for the folder again next time.
            self.forget()
            return (False, None)
        key = (str(cfg), st.st_mtime_ns, st.st_size)
        if key != self._key:
            self.parses += 1
            try:
                self._mode = self._parse(self._lfs_dir)
            except Exception:
                self._mode = None
            self._key = key
        return (True, self._mode)


__all__ = ["LfsVrModeReader", "VrMode"]
