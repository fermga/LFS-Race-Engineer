"""What exactly is running: version, source commit and build date.

A packaged build ships a small ``build_info.json`` written by
``scripts/build.ps1`` (version from ``pyproject.toml``, the git commit the
binary was built from, and the build time). In a source checkout there is
no such file and only the version is known.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

from . import __version__

BUILD_INFO_FILENAME = "build_info.json"


@dataclass(frozen=True)
class BuildInfo:
    version: str
    commit: str | None = None
    built_utc: str | None = None
    dirty: bool = False

    @property
    def short_commit(self) -> str | None:
        return self.commit[:7] if self.commit else None

    def describe(self) -> str:
        """One line for an About box or a log header."""
        if not self.commit:
            return self.version
        suffix = "+dirty" if self.dirty else ""
        when = f", {self.built_utc[:10]}" if self.built_utc else ""
        return f"{self.version} (build {self.short_commit}{suffix}{when})"


def _candidate_files() -> list[Path]:
    out: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        out.append(Path(meipass) / BUILD_INFO_FILENAME)
    if getattr(sys, "frozen", False):
        out.append(Path(sys.executable).resolve().parent / BUILD_INFO_FILENAME)
    return out


def get_build_info() -> BuildInfo:
    """Return the build record, or a version-only record for source runs."""
    for path in _candidate_files():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(raw, dict):
            continue
        commit = raw.get("commit")
        built = raw.get("built_utc")
        return BuildInfo(
            version=str(raw.get("version") or __version__),
            commit=str(commit) if commit else None,
            built_utc=str(built) if built else None,
            dirty=bool(raw.get("dirty", False)),
        )
    return BuildInfo(version=__version__)
