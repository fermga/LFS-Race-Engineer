"""Local driver and spectator launch, isolated from Qt and the web observer.

Starts pass the selected InSim port on the command line. Optional display
changes last only for this launch. Recovery also understands unfinished
OutGauge restores from older builds.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Sequence
from enum import IntEnum
from pathlib import Path
from typing import BinaryIO

from .. import user_dirs
from ..lfs_program import is_lfs_exe


class Result(IntEnum):
    OK = 0
    BUSY = 10
    CONFIG = 11
    START = 12
    RESTORE = 13
    CHECK = 14
    SUPERVISED = 15
    CHANGED = 16


_SHOW_PEDALS = 0x80
_ORIGINAL = {"show_pedals": False, "mirror_follow": True}


def journal(*, legacy: bool = False) -> Path:
    name = "spectator-outgauge.json" if legacy else "spectator-pedals.json"
    return user_dirs.data_dir() / name


def has_pending() -> bool:
    return journal().exists() or journal(legacy=True).exists()


def hidden_studio(*args: str) -> subprocess.Popen[bytes]:
    """Run one of Studio's internal switches in a hidden process of its own."""
    env = os.environ.copy()
    command = [sys.executable]
    if getattr(sys, "frozen", False):
        env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    else:
        command.extend(["-m", "lfs_telemetry.studio"])
    # No pipes or Qt ownership: closing Studio cannot cancel what it does.
    return subprocess.Popen(
        [*command, *args],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def _running(image: str = "LFS.exe") -> bool:
    # A failed process check cannot authorize a launch or recovery.
    if sys.platform != "win32" or not os.environ.get("SYSTEMROOT"):
        raise OSError("Windows required")
    tool = Path(os.environ["SYSTEMROOT"]) / "System32" / "tasklist.exe"
    listing = subprocess.check_output(
        [str(tool), "/NH", "/FO", "CSV"],
        creationflags=subprocess.CREATE_NO_WINDOW,
        timeout=8,
    )
    names = re.findall(rb'^"([^"]+)","[0-9]+",', listing, re.MULTILINE)
    if not names:
        raise OSError("No process list")
    return any(name.lower() == image.lower().encode("ascii") for name in names)


def _validate_exe(exe: Path) -> None:
    if (
        not exe.is_absolute()
        or not is_lfs_exe(exe)
        or str(exe).startswith("\\\\")
        or not exe.is_file()
        or exe.resolve(strict=True) != exe
    ):
        raise ValueError("Select the local LFS.exe")


def _regular(path: Path) -> bool:
    return path.is_file() and not path.is_symlink() and path.stat().st_nlink == 1


def _setting(data: bytes, name: bytes, digits: bytes) -> tuple[int, int, int] | None:
    # Count malformed duplicates too. Other fields can contain local encodings.
    if b"\x00" in data or data.startswith(b"\xef\xbb\xbf"):
        return None
    pattern = rb"(?i)(?:\A|(?<=[\r\n]))[ \t]*" + name + rb"\b[^\r\n]*"
    lines = list(re.finditer(pattern, data))
    if len(lines) != 1:
        return None
    line = lines[0]
    match = re.fullmatch(rb"[ \t]*" + name + rb"[ \t]+(" + digits + rb")[ \t]*", line[0])
    if not match or (number := int(match[1])) > 0xFFFFFFFF:
        return None
    return number, line.start() + match.start(1), line.start() + match.end(1)


def _remember(exe: Path, originals: set[str], *, replace: bool = False) -> None:
    # Never copy cfg.txt, a line of it, or even the other bits into Studio.
    pending = journal()
    record = {"exe": str(exe), **{key: _ORIGINAL[key] for key in originals}}
    # A partial restore must not undo new user changes on the next retry.
    target = None
    try:
        with (
            tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=pending.parent, delete=False
            )
            if replace
            else pending.open("x", encoding="utf-8")
        ) as file:
            target = Path(file.name)
            json.dump(record, file)
            file.flush()
            os.fsync(file.fileno())
        if replace:
            target.replace(pending)
    except OSError:
        if target is not None:
            target.unlink(missing_ok=True)
        raise


def _write_display(stream: BinaryIO, data: bytes, edits: list[tuple[int, int, bytes]]) -> None:
    # Normally only the digits themselves need writing. If Screen Flags
    # changes width, include its suffix, with any later change applied.
    edits.sort()
    updated = data
    spans: list[tuple[int, int | None]] = []
    for start, end, digits in reversed(edits):
        updated = updated[:start] + digits + updated[end:]
        if len(digits) != end - start:
            spans = [(start, None)]
        else:
            spans.append((start, end))

    def write(source: bytes) -> None:
        for start, stop in spans:
            stream.seek(start)
            value = source[start:stop]
            if stream.write(value) != len(value):
                raise OSError("Could not write display setting")
            if stop is None:
                stream.truncate()
        os.fsync(stream.fileno())

    try:
        write(updated)
    except OSError:
        # Roll back a short write before any launch or retry.
        write(data)
        raise


def _display(exe: Path, options: set[str], *, restore: bool) -> set[str]:
    """Apply each option independently and return any unreadable settings."""
    path = exe.with_name("cfg.txt")
    if not _regular(path):
        return options
    try:
        stream = path.open("r+b", buffering=0)
    except PermissionError:
        return options
    with stream:
        data = stream.read()
        edits: dict[str, tuple[int, int, bytes]] = {}
        missing = options.copy()
        if "show_pedals" in options:
            flags = _setting(data, rb"Screen[ \t]+Flags", rb"0|[1-9][0-9]{0,9}")
            if flags is not None:
                missing.remove("show_pedals")
                number, start, end = flags
                if bool(number & _SHOW_PEDALS) == restore:
                    digits = str(number ^ _SHOW_PEDALS).encode("ascii")
                    edits["show_pedals"] = start, end, digits
        if "mirror_follow" in options:
            mirror = _setting(data, rb"Mirror[ \t]+Follow", rb"[01]")
            if mirror is not None:
                missing.remove("mirror_follow")
                number, start, end = mirror
                if number == (0 if restore else 1):
                    edits["mirror_follow"] = start, end, b"1" if restore else b"0"
        if edits:
            if not restore:
                _remember(exe, set(edits))
            _write_display(stream, data, list(edits.values()))
        return missing


def _mode(data: bytes) -> tuple[bytes, int]:
    lines = list(re.finditer(rb"(?m)^[ \t]*OutGauge[ \t]+Mode\b([^\r\n]*)", data))
    if len(lines) != 1:
        raise ValueError("Missing or repeated OutGauge Mode")
    line = lines[0]
    match = re.fullmatch(rb"[ \t]+([012])[ \t]*", line[1])
    if not match:
        raise ValueError("Invalid OutGauge Mode")
    return match[1], line.start(1) + match.start(1)


def _restore_mode(path: Path, original: bytes) -> None:
    # LFS may have rewritten or reordered settings at exit. Never put back
    # a saved file, or even a saved line at a previously calculated offset.
    with path.open("r+b", buffering=0) as cfg:
        current, offset = _mode(cfg.read())
        if current != b"2":
            raise ValueError("OutGauge changed")
        cfg.seek(offset)
        if cfg.write(original) != 1:
            raise OSError("Could not write OutGauge Mode")
        os.fsync(cfg.fileno())


def _restore(exe: Path, *, legacy: bool = False) -> Result:
    pending = journal(legacy=legacy)
    try:
        if not _regular(pending):
            return Result.RESTORE
        record = json.loads(pending.read_text(encoding="utf-8"))
        if not isinstance(record, dict) or record.get("exe") != str(exe):
            return Result.RESTORE
        if legacy:
            if set(record) != {"exe", "mode"} or record.get("mode") not in ("0", "1"):
                return Result.RESTORE
        else:
            options = set(record) - {"exe"}
            if not options or not options <= _ORIGINAL.keys():
                return Result.RESTORE
            if any(record[key] is not _ORIGINAL[key] for key in options):
                return Result.RESTORE
        # A restarted Studio may find an orphaned session still playing.
        while _running():
            time.sleep(2)
        _validate_exe(exe)
        result = Result.OK
        if legacy:
            original = record["mode"].encode("ascii")
            path = exe.with_name("cfg.txt")
            if not _regular(path):
                return Result.RESTORE
            current, _ = _mode(path.read_bytes())
            if current == b"2":
                _restore_mode(path, original)
            elif current != original:
                result = Result.CHANGED
        else:
            missing = _display(exe, options, restore=True)
            if missing:
                if missing != options:
                    _remember(exe, missing, replace=True)
                return Result.RESTORE
        pending.unlink()
        return result
    except (OSError, ValueError, subprocess.SubprocessError):
        return Result.RESTORE


def _child_environment() -> dict[str, str]:
    """For a program that must load its own DLLs, not Studio's bundled ones.

    Only for a helper process: it changes where this one looks for DLLs.
    """
    env = os.environ.copy()
    if getattr(sys, "frozen", False) and sys.platform == "win32":
        import ctypes

        if not ctypes.windll.kernel32.SetDllDirectoryW(None):
            raise OSError("Could not reset the DLL directory")
        bundle = Path(vars(sys)["_MEIPASS"])
        env["PATH"] = os.pathsep.join(
            part
            for part in env.get("PATH", "").split(os.pathsep)
            if not Path(part).is_relative_to(bundle)
        )
    return env


def _start(exe: Path, port: int, windowed: bool | None = None) -> subprocess.Popen[bytes]:
    env = _child_environment()
    command = [str(exe), f"/insim={port}"]
    if windowed is not None:
        command.append("/windowed=yes" if windowed else "/windowed=no")
    return subprocess.Popen(command, cwd=exe.parent, env=env)


def _launch(exe: Path, insim: int, options: set[str], windowed: bool | None) -> Result:
    if not 1 <= insim <= 65535:
        return Result.CONFIG
    try:
        if _running():
            return Result.BUSY
    except (OSError, subprocess.SubprocessError):
        return Result.CHECK
    try:
        _validate_exe(exe)
    except (OSError, ValueError):
        return Result.CONFIG
    result = Result.OK
    try:
        if options:
            _display(exe, options, restore=False)
        _start(exe, insim, windowed).wait()
    except (OSError, subprocess.SubprocessError):
        result = Result.START
    finally:
        if options and journal().exists() and _restore(exe) != Result.OK:
            result = Result.RESTORE
    return result


def supervise(
    exe: Path,
    insim: int = 0,
    *,
    recover: bool = False,
    show_pedals: bool = False,
    hide_chase_mirror: bool = False,
    windowed: bool | None = None,
) -> Result:
    """Serialize starts and recovery across Studio instances for this user."""
    if recover and not has_pending():
        return Result.OK
    try:
        # Older helpers use this same lock, even though their journal differs.
        lock_path = journal(legacy=True).with_suffix(".lock")
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with lock_path.open("a+b") as lock:
            try:
                if sys.platform == "win32":
                    import msvcrt

                    lock.seek(0)
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                return Result.SUPERVISED
            if recover:
                if journal().exists():
                    return _restore(exe)
                return _restore(exe, legacy=True) if journal(legacy=True).exists() else Result.OK
            if has_pending():
                # Only --recover can touch a legacy setting. Never combine
                # a restoration and a launch in the same invocation.
                return Result.RESTORE
            options = set()
            if show_pedals:
                options.add("show_pedals")
            if hide_chase_mirror:
                options.add("mirror_follow")
            return _launch(exe, insim, options, windowed)
    except OSError:
        return Result.RESTORE if recover else Result.CONFIG


def main(args: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--recover", action="store_true")
    action.add_argument("--insim", type=int, default=0)
    parser.add_argument("--show-pedals", action="store_true")
    parser.add_argument("--hide-chase-mirror", action="store_true")
    parser.add_argument("--windowed", choices=("yes", "no"))
    options = parser.parse_args(args)
    if options.recover and (options.show_pedals or options.hide_chase_mirror or options.windowed):
        parser.error("Display options require --insim")
    return supervise(
        options.exe,
        options.insim,
        recover=options.recover,
        show_pedals=options.show_pedals,
        hide_chase_mirror=options.hide_chase_mirror,
        windowed=None if options.windowed is None else options.windowed == "yes",
    )
