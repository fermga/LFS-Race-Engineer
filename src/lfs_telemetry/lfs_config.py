"""Build manual connection instructions without accessing game files."""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Mapping

# Required LFS cfg.txt key/value pairs (LFS keys are case-sensitive,
# space-separated). Values are the strings as they must appear on disk.
#
# NOTE: InSim has no cfg.txt key in LFS — it is started at runtime
# with ``/insim <port>`` in the LFS console or by launching with
# ``LFS.exe /insim=29999``. Writing an ``InSim Port`` entry makes LFS
# show a red "unknown setting" warning at the top of the screen.
REQUIRED_SETTINGS: dict[str, str] = {
    "OutSim Mode": "2",  # 0=off 1=driving 2=driving+replay
    "OutSim Opts": "1ff",  # OutSimPack2 extended payload (all blocks)
    "OutSim Delay": "1",  # ~10 ms (LFS ticks at 100 Hz)
    "OutSim IP": "127.0.0.1",
    "OutSim Port": "30000",
    "OutSim ID": "0",
    "OutGauge Mode": "1",
    "OutGauge Delay": "1",
    "OutGauge IP": "127.0.0.1",
    "OutGauge Port": "30001",
    "OutGauge ID": "0",
}


def is_lfs_running() -> bool:
    """True if an ``LFS.exe`` process is running (Windows only)."""
    if not sys.platform.startswith("win"):
        return False
    try:
        # Bytes, not text: tasklist answers in the console code page, and its
        # localised "no tasks" message does not decode in the ANSI one.
        out = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq LFS.exe", "/NH", "/FO", "CSV"],
            capture_output=True,
            timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return b"lfs.exe" in (out or b"").lower()


def required_settings(overrides: Mapping[str, str] | None = None) -> dict[str, str]:
    """:data:`REQUIRED_SETTINGS` with caller overrides (ports, address)."""
    merged = dict(REQUIRED_SETTINGS)
    for key, value in (overrides or {}).items():
        if key not in REQUIRED_SETTINGS:
            raise KeyError(f"not a setting this module manages: {key!r}")
        merged[key] = str(value)
    return merged


def manual_instructions(overrides: Mapping[str, str] | None = None) -> str:
    """Return the copy/paste-ready snippet shown to users."""
    blocks: list[str] = []
    last_prefix: str | None = None
    for key, value in required_settings(overrides).items():
        prefix = key.split(" ", 1)[0]
        if last_prefix is not None and prefix != last_prefix:
            blocks.append("")
        blocks.append(f"{key} {value}")
        last_prefix = prefix
    return "\n".join(blocks)
