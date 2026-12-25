"""Open Crew Chief for Live for Speed next to a capture.

Crew Chief is a program of its own, with its own installer, voice and
settings (https://thecrewchief.org). Studio does not ship it, does not close
it and does not change its settings. It looks up the installation, leaves an
open Crew Chief alone and otherwise starts it with Live for Speed chosen.

The windowed launcher dispatches ``--open-crew-chief`` before importing Qt.
A short process of its own does the work: listing the processes can take a
while, and what Studio starts itself inherits the folder of Studio's DLLs.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Sequence
from enum import IntEnum
from pathlib import Path

from .replay_launch import _child_environment, _running, hidden_studio

_IMAGE = "CrewChiefV4.exe"
#: Where its installer writes the folder of the program.
_INSTALLED = r"SOFTWARE\Britton IT Ltd\InstalledProducts\CrewChiefV4"

#: Crew Chief listens for OutSim on every address of the PC, on this port.
OUTSIM_PORT = 30000
#: A capture of an LFS on the same PC listens on 127.0.0.1 alone, where LFS
#: sends. Windows then lets both have the port: what goes to 127.0.0.1
#: reaches the capture, and a copy sent to this other loopback address
#: reaches Crew Chief. Nobody has to change ports.
LOOPBACK = "127.0.0.2"


class Result(IntEnum):
    """What came of it: the exit code of the helper process."""

    OPENED = 0
    ALREADY_OPEN = 3
    MISSING = 4
    FAILED = 5


def find() -> Path | None:
    """The installed program, or ``None``."""
    if sys.platform != "win32":
        return None
    import winreg

    # The installer is a 32-bit one. Look in the other view too, for the day it is not.
    for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, _INSTALLED, access=winreg.KEY_READ | view
            ) as key:
                folder, _kind = winreg.QueryValueEx(key, "InstallLocation")
        except OSError:
            continue
        exe = Path(str(folder)) / _IMAGE
        if exe.is_absolute() and exe.is_file():
            return exe
    return None


def _start(exe: Path) -> None:
    """Start it with LFS chosen in its list of games. It outlives Studio."""
    subprocess.Popen(
        [str(exe), "-game", "LFS"],
        cwd=exe.parent,
        env=_child_environment(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def open_for_lfs() -> Result:
    """Open Crew Chief for LFS unless it is open already, for whatever game."""
    exe = find()
    if exe is None:
        return Result.MISSING
    try:
        # A second instance only asks the user which of the two to close.
        if _running(_IMAGE):
            return Result.ALREADY_OPEN
        _start(exe)
    except (OSError, subprocess.SubprocessError):
        return Result.FAILED
    return Result.OPENED


def launch() -> subprocess.Popen[bytes]:
    """Do it in a process of its own, without waiting. Its exit code is a :class:`Result`."""
    return hidden_studio("--open-crew-chief")


def log_line(outcome: int | OSError) -> str:
    """What the log of the capture says of it, in English like the rest of the log."""
    said: dict[int, str] = {
        Result.OPENED: "opened with LFS chosen",
        Result.ALREADY_OPEN: "already open: left as it is",
        Result.MISSING: "not installed on this PC",
    }
    if isinstance(outcome, OSError):
        return f"[crew chief] could not be opened: {outcome}"
    return f"[crew chief] {said.get(outcome, f'could not be opened (code={outcome})')}"


def main(args: Sequence[str]) -> int:
    argparse.ArgumentParser(description=__doc__).parse_args(args)
    return open_for_lfs()
