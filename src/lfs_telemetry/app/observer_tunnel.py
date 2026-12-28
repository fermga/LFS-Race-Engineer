"""One temporary Cloudflare Quick Tunnel to the local Observer pairing server.

The windowed launcher dispatches --engineer-tunnel before importing Qt.
Studio owns a Windows kill-on-close job. Its worker receives the executable
path and local port over a pipe only after joining that job. Only the worker resets
PyInstaller's DLL directory and starts cloudflared. No output is logged.
"""

from __future__ import annotations

import ctypes
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import IO

_START_TIMEOUT = 120.0
_DNS_TIMEOUT = 15 * 60.0
_DNS_RETRY = 5.0
_WAITING_DNS = "waiting_dns"
_ERRORS = {"missing", "config", "version", "timeout", "closed", "start"}
#: The address that Cloudflare gives a tunnel without an account.
TUNNEL_URL = re.compile(r"https://[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.trycloudflare\.com")
_VERSION = re.compile(
    rb"cloudflared version \d{4}\.(?:0?[1-9]|1[0-2])\.\d{1,4}(?: \(built [^\r\n]*\))?"
)
_EXE = re.compile(r"cloudflared(?:-windows-amd64)?\.exe", re.ASCII | re.I)
_HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _local_exe(exe: Path) -> bool:
    if (
        not isinstance(exe, Path)
        or not exe.is_absolute()
        or str(exe).startswith("\\\\")
        or not _EXE.fullmatch(exe.name)
    ):
        return False
    try:
        if sys.platform == "win32" and ctypes.windll.kernel32.GetDriveTypeW(exe.anchor) != 3:
            return False
        return exe.is_file() and exe.resolve(strict=True) == exe
    except (OSError, ValueError, RuntimeError):
        return False


def find_cloudflared(preferred: str = "") -> Path | None:
    """Try a previously selected file and Windows installer locations, never PATH."""
    if sys.platform == "win32":
        if preferred and _local_exe(candidate := Path(preferred)):
            return candidate
        folder = ctypes.create_unicode_buffer(260)
        for key in (0x26, 0x2A):  # CSIDL_PROGRAM_FILES and CSIDL_PROGRAM_FILESX86
            if ctypes.windll.shell32.SHGetFolderPathW(None, key, None, 0, folder) == 0:
                candidate = Path(folder.value) / "cloudflared" / "cloudflared.exe"
                if _local_exe(candidate):
                    return candidate
    return None


def _version_ok(data: bytes) -> bool:
    return _VERSION.fullmatch(data.strip()) is not None


def _invitation(stream: IO[bytes]) -> str:
    """Return only the Quick Tunnel's own HTTPS address after registration."""
    # The standard Quick Tunnel table has two rows (quickTunnelStartupLines).
    # Pairing is enforced by the local Observer server.
    announced = False
    url = ""
    while data := stream.readline(8192):
        line = data.decode("utf-8", "replace")
        if url:
            if "Registered tunnel connection" in line:
                return url
            continue
        _, border, value = line.partition("|")
        if not border:
            continue
        row = value.strip().removesuffix("|").strip()
        if announced:
            if not TUNNEL_URL.fullmatch(row):
                return "config"
            url = row
        elif row.lower().startswith("your quick tunnel has been created!"):
            announced = True
    return "start"


def _wait_for_dns(url: str, process: subprocess.Popen[bytes]) -> bool:
    """Wait for the registered hostname to resolve without contacting the server."""
    # Keep even a blocked resolver in the disposable worker. Studio's DNS
    # timeout and close action both terminate the entire Windows job.
    host = url.removeprefix("https://")
    while process.poll() is None:
        try:
            if socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM):
                return process.poll() is None
        except socket.gaierror:
            pass
        try:
            process.wait(timeout=_DNS_RETRY)
            break
        except subprocess.TimeoutExpired:
            continue
    return False


def _environment(work: Path) -> dict[str, str]:
    # No inherited TUNNEL_*, credentials, proxy, log paths or bundled Qt DLLs.
    base = str(work)
    env = dict.fromkeys(("USERPROFILE", "HOME", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP"), base)
    if sys.platform == "win32":
        windows = ctypes.create_unicode_buffer(260)
        length = ctypes.windll.kernel32.GetWindowsDirectoryW(windows, len(windows))
        if not 0 < length < len(windows):
            raise OSError("Windows directory unavailable")
        env.update(
            SystemRoot=windows.value, WINDIR=windows.value, PATH=windows.value + r"\System32"
        )
    return env


def _serve(exe: Path, port: int, work: Path, notify: Callable[[str], None]) -> str:
    if type(port) is not int or not 1 <= port <= 65535:
        return "config"
    if not _local_exe(exe):
        return "missing"
    # Studio supplies the isolated directory and removes it when the worker exits.
    config = work / "config.yml"
    if config.is_symlink() or not config.is_file() or config.read_bytes() != b"{}\n":
        return "config"
    env = _environment(work)
    if sys.platform == "win32" and getattr(sys, "frozen", False):
        # This process is dedicated to the connector. Never do this in Qt.
        if not ctypes.windll.kernel32.SetDllDirectoryW(None):
            return "start"
    version = subprocess.run(
        [str(exe), "--version"],
        cwd=work,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        creationflags=_HIDDEN,
        timeout=8,
        check=False,
    )
    if version.returncode or not _version_ok(version.stdout):
        return "version"
    # An explicit empty mapping also overrides any system-wide ingress file.
    origin = f"http://127.0.0.1:{port}"
    args = [
        str(exe),
        "tunnel",
        "--config",
        str(config),
        "--no-autoupdate",
        "--metrics",
        "127.0.0.1:0",
        "--url",
        origin,
    ]
    with subprocess.Popen(
        args,
        cwd=work,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        creationflags=_HIDDEN,
    ) as process:
        try:
            assert process.stdout is not None
            url = _invitation(process.stdout)
            if not TUNNEL_URL.fullmatch(url):
                return url
            notify(_WAITING_DNS)
            if not _wait_for_dns(url, process):
                return "closed"
            notify(url)
            while process.stdout.read(8192):
                pass
            return "closed"
        finally:
            if process.poll() is None:
                process.kill()


def _pipe(read: bool) -> IO[bytes]:
    """Use inherited pipes even with pythonw or a windowed frozen executable."""
    if sys.platform == "win32":
        import _winapi
        import msvcrt

        handle = _winapi.GetStdHandle(-10 if read else -11)
        if not handle or _winapi.GetFileType(handle) != 3:  # FILE_TYPE_PIPE
            raise OSError("Expected a pipe")
        current = _winapi.GetCurrentProcess()
        copy = _winapi.DuplicateHandle(
            current, handle, current, 0, False, _winapi.DUPLICATE_SAME_ACCESS
        )
        fd = msvcrt.open_osfhandle(copy, os.O_BINARY | (os.O_RDONLY if read else os.O_WRONLY))
    else:
        fd = os.dup(0 if read else 1)
    return os.fdopen(fd, "rb" if read else "wb")


def main(argv: Sequence[str]) -> int:
    """Private, one-shot worker entry point. Never send diagnostics to Studio."""
    if list(argv) == ["--help"]:
        return 0
    if argv:
        return 2
    try:
        with _pipe(True) as request, _pipe(False) as response:

            def notify(value: str) -> None:
                response.write((value + "\n").encode("ascii"))
                response.flush()

            try:
                payload = json.loads(request.readline(65536))
                exe, port = payload
                error = _serve(Path(exe), port, Path.cwd(), notify)
            except (ValueError, TypeError):
                error = "config"
            except subprocess.TimeoutExpired:
                error = "timeout"
            except (OSError, subprocess.SubprocessError):
                error = "start"
            notify(error)
            return 0
    except OSError:
        return 1


def _kill_on_close(process: subprocess.Popen[bytes]) -> Callable[[], None]:
    """Own the whole Windows process tree, even if Studio crashes."""
    from ctypes import wintypes

    class _JobLimits(ctypes.Structure):
        _fields_ = [
            ("time_limits", ctypes.c_int64 * 2),
            ("flags", wintypes.DWORD),
            ("working_set", ctypes.c_size_t * 2),
            ("active", wintypes.DWORD),
            ("affinity", ctypes.c_size_t),
            ("priorities", wintypes.DWORD * 2),
            ("io_counters", ctypes.c_uint64 * 6),
            ("memory", ctypes.c_size_t * 4),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateJobObjectW
    create.restype = wintypes.HANDLE
    job = create(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    handle = wintypes.HANDLE(job)
    try:
        limits = _JobLimits(flags=0x2000)  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not kernel.SetInformationJobObject(
            handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        # Popen keeps the handle to this exact child alive until it is reaped.
        if not kernel.AssignProcessToJobObject(handle, wintypes.HANDLE(vars(process)["_handle"])):
            raise ctypes.WinError(ctypes.get_last_error())
    except BaseException:
        kernel.CloseHandle(handle)
        raise
    return lambda: kernel.CloseHandle(handle)


class EngineerTunnel:
    """Expose only an Observer server that already requires browser pairing."""

    def __init__(self, executable: Path, port: int) -> None:
        self._request = (executable, port)
        self._lock = threading.Lock()
        self._state = ("", "")
        self._thread: threading.Thread | None = None
        self._stop: Callable[[], None] | None = None
        self._phase = ""
        self._timer: threading.Timer | None = None

    def start(self) -> None:
        with self._lock:
            if self._thread is not None or self._state[1]:
                return
            thread = threading.Thread(target=self._run, name="engineer-tunnel", daemon=True)
            thread.start()
            self._thread = thread

    def status(self) -> tuple[str, str]:
        with self._lock:
            return self._state

    @property
    def waiting_dns(self) -> bool:
        """The connector registered but the public name has not resolved yet."""
        with self._lock:
            return self._phase == _WAITING_DNS

    def _set_phase_locked(self, phase: str) -> None:
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        self._phase = phase
        if phase:
            timeout = _DNS_TIMEOUT if phase == _WAITING_DNS else _START_TIMEOUT
            self._timer = threading.Timer(timeout, self._finish, args=("timeout", phase))
            self._timer.start()

    def _finish(self, error: str, phase: str | None = None) -> None:
        with self._lock:
            # A cancelled timer may already be waiting on the lock.
            if self._state[1] or (phase is not None and phase != self._phase):
                return
            self._set_phase_locked("")
            self._state = ("", error)
            if self._stop:
                self._stop()
                self._stop = None

    def close(self) -> None:
        self._finish("closed")
        if self._thread:
            self._thread.join(timeout=2)

    def _run(self) -> None:
        try:
            with self._lock:
                if self._state[1]:
                    return
                self._set_phase_locked("registering")
            exe, port = self._request
            if type(port) is not int or not 1 <= port <= 65535:
                self._finish("config")
                return
            if sys.platform != "win32" or not _local_exe(exe):
                self._finish("missing")
                return
            with tempfile.TemporaryDirectory(prefix="lfs-tunnel-") as directory:
                work = Path(directory)
                (work / "config.yml").write_bytes(b"{}\n")
                self._supervise(work)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            self._finish("start")

    def _supervise(self, work: Path) -> None:
        exe, port = self._request
        frozen = getattr(sys, "frozen", False)
        args = ["--engineer-tunnel"] if frozen else ["-m", __name__]
        env = _environment(work)
        if not frozen:
            # A source run may have been started with a relative PYTHONPATH.
            env["PYTHONPATH"] = str(Path(__file__).resolve().parents[2])
        with subprocess.Popen(
            [sys.executable, *args],
            cwd=work,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=_HIDDEN,
        ) as worker:
            try:
                with self._lock:
                    if self._state[1]:
                        return
                    self._stop = _kill_on_close(worker)
                assert worker.stdin is not None and worker.stdout is not None
                worker.stdin.write(json.dumps([str(exe), port]).encode("ascii") + b"\n")
                worker.stdin.close()
                phase = worker.stdout.readline(256).decode("ascii").strip()
                if phase != _WAITING_DNS:
                    self._finish(phase if phase in _ERRORS else "start")
                    return
                with self._lock:
                    if self._state[1]:
                        return
                    self._set_phase_locked(_WAITING_DNS)
                result = worker.stdout.readline(256).decode("ascii").strip()
                if not TUNNEL_URL.fullmatch(result):
                    self._finish(result if result in _ERRORS else "start")
                    return
                with self._lock:
                    if self._state[1]:
                        return
                    self._set_phase_locked("")
                    self._state = (result, "")
                worker.wait()
                self._finish("closed")
            finally:
                if worker.poll() is None:
                    worker.kill()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
