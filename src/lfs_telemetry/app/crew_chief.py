"""Open Crew Chief for Live for Speed next to a capture.

Crew Chief is a program of its own, with its own installer, voice and
settings (https://thecrewchief.org). Studio does not ship it. It looks up the
installation, or uses the copy the user points to, leaves an open Crew Chief
alone and otherwise starts it with Live for Speed chosen. The user can also
change its basic settings from Studio (:mod:`.crew_chief_profile`). Crew
Chief reads them when it opens, so an open one is asked to close first and is
opened again.

The windowed launcher dispatches ``--open-crew-chief`` before importing Qt.
A short process of its own does the work: listing the processes can take a
while, and what Studio starts itself inherits the folder of Studio's DLLs.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import subprocess
import sys
import time
from collections.abc import Mapping, Sequence
from enum import IntEnum
from pathlib import Path

from . import crew_chief_profile as profile
from .replay_launch import _child_environment, _running, hidden_studio

#: Its installer, at the address its own updater takes it from.
DOWNLOAD = "https://thecrewchief.org/downloads.php"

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

#: Longest wait for Crew Chief to close after it is asked to.
_CLOSING_S = 15.0


class Result(IntEnum):
    """What came of it: the exit code of the helper process."""

    OPENED = 0
    ALREADY_OPEN = 3
    MISSING = 4
    FAILED = 5
    #: Opened for the first time ever. It has only now made its list of games.
    FIRST_TIME = 6
    SAVED = 7
    RESTARTED = 8


def _on_the_network(exe: Path) -> bool:
    if sys.platform != "win32" or exe.drive.startswith("\\\\"):
        return True
    import ctypes

    return ctypes.WinDLL("kernel32").GetDriveTypeW(exe.anchor) == 4  # DRIVE_REMOTE


def find(preferred: str = "") -> Path | None:
    """The copy the user chose while it is there, else the installed one, or ``None``.

    Studio asks from the thread of its window. A copy on the network does not
    count: a server that does not answer would hold it.
    """
    if sys.platform != "win32":
        return None
    exe = Path(preferred)
    if (
        exe.name.lower() == _IMAGE.lower()
        and exe.is_absolute()
        and not _on_the_network(exe)
        and exe.is_file()
    ):
        return exe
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


def open_for_lfs(preferred: str = "") -> Result:
    """Open Crew Chief for LFS unless it is open already, for whatever game."""
    exe = find(preferred)
    if exe is None:
        return Result.MISSING
    try:
        # A second instance only asks the user which of the two to close.
        if _running(_IMAGE):
            return Result.ALREADY_OPEN
        saved = profile.active()
        if saved is not None:
            # LFS has to be in its list of games to be chosen. If the profile
            # cannot be changed, it still opens, with the game it had.
            with contextlib.suppress(profile.ProfileError):
                profile.write(saved, {})
        _start(exe)
    except (OSError, subprocess.SubprocessError):
        return Result.FAILED
    return Result.OPENED if saved is not None else Result.FIRST_TIME


def _close(exe: Path) -> bool:
    """Ask an open Crew Chief to close, as its own documentation says, and wait for it."""
    subprocess.run(
        [str(exe), "-c_exit"],
        cwd=exe.parent,
        env=_child_environment(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=_CLOSING_S,
        check=False,
    )
    deadline = time.monotonic() + _CLOSING_S
    while _running(_IMAGE):
        if time.monotonic() > deadline:
            return False
        time.sleep(0.3)
    return True


def apply(changes: Mapping[str, bool | int], preferred: str = "") -> Result:
    """Save settings in the active profile. An open Crew Chief is closed and opened again."""
    exe, saved = find(preferred), profile.active()
    if exe is None or saved is None:
        return Result.MISSING
    try:
        was_open = _running(_IMAGE)
        if was_open and not _close(exe):
            return Result.FAILED
    except (OSError, subprocess.SubprocessError):
        return Result.FAILED
    outcome = Result.SAVED
    try:
        profile.write(saved, changes)
    except profile.ProfileError:
        outcome = Result.FAILED
    if was_open:
        # Whatever came of it, never leave the driver without the one that was open.
        with contextlib.suppress(OSError):
            _start(exe)
            outcome = Result.RESTARTED if outcome is Result.SAVED else outcome
    return outcome


def _image(pid: int) -> str:
    """The file name of the program a process runs, or ``""`` if Windows does not say."""
    if sys.platform != "win32":
        return ""
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32")
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    query = kernel.QueryFullProcessImageNameW
    query.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, wintypes.LPDWORD]
    process = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not process:
        return ""
    try:
        path = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(path))
        return Path(path.value).name if query(process, 0, path, ctypes.byref(size)) else ""
    finally:
        kernel.CloseHandle(process)


def look() -> tuple[bool, int]:
    """Whether Crew Chief is open, and its window: 0 when it is in the notification area.

    It goes by the windows there are, which takes a few milliseconds. The
    list of processes takes too long for Studio's own process.
    """
    if sys.platform != "win32":
        return False, 0
    import ctypes
    from ctypes import wintypes

    user = ctypes.WinDLL("user32")
    owner = user.GetWindowThreadProcessId
    owner.argtypes = [wintypes.HWND, wintypes.LPDWORD]
    user.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
    user.GetWindow.restype = wintypes.HWND
    user.IsWindowVisible.argtypes = user.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    ours: dict[int, bool] = {}
    windows: list[int] = []

    def visit(window: int, _unused: int) -> bool:
        process = wintypes.DWORD()
        owner(window, ctypes.byref(process))
        pid = process.value
        if pid not in ours:
            ours[pid] = _image(pid).lower() == _IMAGE.lower()
        # The main one has a title and is not a dialog of another (GW_OWNER).
        # Minimized, it is still a visible window.
        if (
            ours[pid]
            and user.IsWindowVisible(window)
            and user.GetWindowTextLengthW(window)
            and not user.GetWindow(window, 4)
        ):
            windows.append(window)
        return True

    prototype = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.EnumWindows.argtypes = [prototype, wintypes.LPARAM]
    user.EnumWindows(prototype(visit), 0)
    return any(ours.values()), windows[0] if windows else 0


def show(window: int) -> None:
    """Bring its window to the front. Windows allows it to the program in use."""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes

    user = ctypes.WinDLL("user32")
    user.IsIconic.argtypes = user.SetForegroundWindow.argtypes = [wintypes.HWND]
    user.ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]
    if user.IsIconic(window):
        user.ShowWindowAsync(window, 9)  # SW_RESTORE, without waiting for Crew Chief
    user.SetForegroundWindow(window)


def launch(
    changes: Mapping[str, bool | int] | None = None, *, preferred: str = ""
) -> subprocess.Popen[bytes]:
    """Open Crew Chief, or save ``changes``, in a process of its own and without waiting.

    Its exit code is a :class:`Result`.
    """
    extra = ["--exe", preferred] if preferred else []
    if changes is not None:
        extra += ["--apply", json.dumps(changes)]
    return hidden_studio("--open-crew-chief", *extra)


def log_line(outcome: int | OSError) -> str:
    """What the log of the capture says of it, in English like the rest of the log."""
    said: dict[int, str] = {
        Result.OPENED: "opened with LFS chosen",
        Result.FIRST_TIME: "opened for the first time: the next time it opens with LFS chosen",
        Result.ALREADY_OPEN: "already open: left as it is",
        Result.MISSING: "not found on this PC",
    }
    if isinstance(outcome, OSError):
        return f"[crew chief] could not be opened: {outcome}"
    return f"[crew chief] {said.get(outcome, f'could not be opened (code={outcome})')}"


def main(args: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", default="", metavar="PATH")
    parser.add_argument("--apply", type=json.loads, metavar="JSON")
    asked = parser.parse_args(args)
    if asked.apply is None:
        return open_for_lfs(asked.exe)
    return apply(asked.apply, asked.exe) if isinstance(asked.apply, dict) else Result.FAILED
