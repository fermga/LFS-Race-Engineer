"""Run ``lfs-telemetry capture`` as a managed background subprocess.

Used by the Capture tab of Studio so the user can configure InSim
host/ports and start / stop a capture without leaving the application.
Output goes to the workspace folder Studio is browsing, so the catalog
picks it up.

The subprocess runs the same packaged executable (``sys.executable``)
with the hidden ``--cli`` switch, which delegates to
``lfs_telemetry.cli.main``. That keeps the canonical capture pipeline as
the single source of truth (per-lap slicing, lap numbering…) instead of
duplicating it inside Studio.

Stopping
--------
:meth:`CaptureRunner.stop` asks, and then insists:

1. it writes the sentinel file the capture watches from its first
   moment (``--stop-file``). The capture closes its files and exits; this
   is the only step a healthy capture ever sees, and it works when Studio
   has no console to send a Ctrl+Break from (the windowed executable);
2. if the process is still there after :data:`STOP_GRACE_S`, it is
   terminated;
3. if it is still there :data:`KILL_GRACE_S` later, it is killed.

``stop()`` returns at once (it is called from the GUI thread); the
waiting is done on a thread, which is not a daemon: Studio does not exit
while a capture that was told to stop may still hold the UDP ports.
"""

from __future__ import annotations

import contextlib
import os
import subprocess
import sys
import threading
from collections import deque
from collections.abc import Sequence
from pathlib import Path

from ..telemetry.constants import (
    INSIM_DEFAULT_PORT,
    OUTGAUGE_DEFAULT_PORT,
    OUTSIM_DEFAULT_PORT,
)
from ..telemetry.session_naming import safe_token, timestamp_tag


def cli_launch_prefix(frozen: bool | None = None) -> list[str]:
    """Arguments that make ``sys.executable`` run the telemetry CLI.

    Under a regular interpreter that is ``-m lfs_telemetry`` (the package
    ``__main__`` dispatches to the CLI). A PyInstaller-frozen exe has no
    ``-m``, so the launcher's hidden ``--cli`` switch is used instead.
    """
    if frozen is None:
        frozen = bool(getattr(sys, "frozen", False))
    return ["--cli"] if frozen else ["-m", "lfs_telemetry"]


#: Seconds a capture gets to stop by itself once it was asked to (close its
#: files, say goodbye to LFS) before it is terminated. A healthy capture
#: needs well under a second.
STOP_GRACE_S = 5.0
#: Seconds a terminated capture gets before it is killed.
KILL_GRACE_S = 2.0


class CaptureRunner:
    """Spawn / supervise one ``lfs-telemetry capture`` subprocess at a time.

    ``launcher`` is the command the capture arguments are appended to; left
    out, it is this interpreter (or the packaged executable) running the
    telemetry CLI. ``stop_grace_s`` and ``kill_grace_s`` are the two waits
    of :meth:`stop`.
    """

    def __init__(
        self,
        log_lines: int = 400,
        *,
        launcher: Sequence[str] | None = None,
        stop_grace_s: float = STOP_GRACE_S,
        kill_grace_s: float = KILL_GRACE_S,
    ) -> None:
        self._launcher = list(launcher) if launcher is not None else None
        self.stop_grace_s = float(stop_grace_s)
        self.kill_grace_s = float(kill_grace_s)
        self._proc: subprocess.Popen | None = None
        self._reader: threading.Thread | None = None
        self._stopper: threading.Thread | None = None
        self._lock = threading.Lock()
        self._log: deque[str] = deque(maxlen=log_lines)
        self._exit_code: int | None = None
        self._cmd_str: str = ""
        self._out_path: Path | None = None
        self._stop_file: Path | None = None
        self._live_file: Path | None = None

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    @property
    def running(self) -> bool:
        with self._lock:
            return self._proc is not None and self._proc.poll() is None

    def status(self) -> dict:
        with self._lock:
            running = self._proc is not None and self._proc.poll() is None
            return {
                "running": running,
                "exit_code": self._exit_code,
                "log": list(self._log),
                "cmd": self._cmd_str,
                "output": str(self._out_path) if self._out_path else "",
                "live_file": str(self._live_file or ""),
            }

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(
        self,
        *,
        workspace: Path,
        stem: str = "stint",
        seconds: float = 0.0,
        laps: int = 0,
        warmup_laps: int = 0,
        per_lap: bool = True,
        include_out_lap: bool = True,
        insim_host: str = "127.0.0.1",
        insim_port: int = INSIM_DEFAULT_PORT,
        outsim_port: int = OUTSIM_DEFAULT_PORT,
        outgauge_port: int = OUTGAUGE_DEFAULT_PORT,
        write_csv: bool = True,
    ) -> str:
        if self.running:
            return "Already running"
        workspace = Path(workspace)
        workspace.mkdir(parents=True, exist_ok=True)

        ts = timestamp_tag()
        safe_stem = safe_token(stem, extra_allowed="-_") if stem else "stint"
        if safe_stem == "unknown":
            safe_stem = "stint"
        if write_csv:
            # Each capture lands in its own subfolder under the workspace, so
            # the aggregate stint CSV and the per-lap CSVs stay grouped and
            # don't pollute the workspace root. The catalog scans recursively
            # so the new files show up on the next reload.
            session_dir = workspace / f"{safe_stem}_{ts}"
            session_dir.mkdir(parents=True, exist_ok=True)
            out_path = session_dir / f"{safe_stem}_{ts}.csv"
        else:
            # Overlay-only mode: no per-session folder, no CSV. Reuse a
            # single hidden directory under the workspace for live.json
            # and the stop sentinel so we don't litter the catalog with
            # empty session folders.
            session_dir = workspace / "_overlay"
            session_dir.mkdir(parents=True, exist_ok=True)
            # The CLI still requires a positional output path; nothing
            # will be written to it because --no-csv is passed below.
            out_path = session_dir / f"{safe_stem}.csv"

        argv: list[str] = ["capture", str(out_path)]
        argv += [
            "--insim-host",
            str(insim_host or "127.0.0.1"),
            "--insim-port",
            str(int(insim_port)),
            "--outsim-port",
            str(int(outsim_port)),
            "--outgauge-port",
            str(int(outgauge_port)),
            "--warmup-laps",
            str(max(0, int(warmup_laps))),
        ]
        if seconds and seconds > 0:
            argv += ["--seconds", str(float(seconds))]
        if laps and laps > 0:
            argv += ["--laps", str(int(laps))]
        if per_lap:
            argv += ["--per-lap"]
        if include_out_lap:
            argv += ["--include-out-lap"]
        if not write_csv:
            argv += ["--no-csv"]

        # Sentinel file used by stop(): when the GUI parent has no
        # console (PyInstaller windowed exe), GenerateConsoleCtrlEvent
        # fails with WinError 6, so we fall back to a file the child
        # polls.
        stop_file = session_dir / ".stop"
        with contextlib.suppress(OSError):
            stop_file.unlink()
        argv += ["--stop-file", str(stop_file)]

        # Live snapshot file (consumed by the Studio Live tab to drive
        # the in-game-style overlay). The CLI refreshes it at ~10 Hz.
        live_file = session_dir / "live.json"
        with contextlib.suppress(OSError):
            live_file.unlink()
        argv += ["--live-file", str(live_file)]

        launcher = self._launcher
        if launcher is None:
            launcher = [sys.executable, *cli_launch_prefix()]
        cmd = [*launcher, *argv]

        creationflags = 0
        if os.name == "nt":
            # Its own process group: a Ctrl+C typed in the console Studio
            # was started from does not reach the capture behind its back.
            creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)

        with self._lock:
            self._log.clear()
            self._exit_code = None
            self._cmd_str = " ".join(cmd)
            self._out_path = out_path
            self._stop_file = stop_file
            self._live_file = live_file
            self._stopper = None
            self._proc = subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=creationflags,
            )
            self._reader = threading.Thread(
                target=self._pump_output,
                name="capture-reader",
                daemon=True,
            )
            self._reader.start()

        return f"Started: {out_path.name}"

    def _pump_output(self) -> None:
        proc = self._proc
        if proc is None or proc.stdout is None:
            return
        try:
            for line in proc.stdout:
                self._log_line(proc, line.rstrip("\r\n"))
        except Exception as exc:
            self._log_line(proc, f"[runner] reader error: {exc}")
        finally:
            code = proc.wait()
            with self._lock:
                # A reader that outlives its capture must not write into
                # the state of the next one.
                if self._proc is proc:
                    self._exit_code = code
                    self._log.append(f"[runner] process exited (code={code})")

    def _log_line(self, proc: subprocess.Popen, line: str) -> None:
        with self._lock:
            if self._proc is proc:
                self._log.append(line)

    def stop(self) -> str:
        """Ask the capture to stop, and see to it that it does.

        Returns at once with a word for the status line. See the module
        docstring for what happens if the capture does not obey.
        """
        with self._lock:
            proc = self._proc
            stop_file = self._stop_file
            stopping = self._stopper is not None and self._stopper.is_alive()
        if proc is None or proc.poll() is not None:
            return "Not running"
        if stopping:
            return "Stopping\u2026"
        grace_s = self.stop_grace_s
        try:
            if stop_file is None:
                raise OSError("no stop file")
            stop_file.parent.mkdir(parents=True, exist_ok=True)
            stop_file.write_text("stop\n", encoding="utf-8")
        except OSError as exc:
            # The capture cannot be asked: there is nothing to wait for.
            self._log_line(proc, f"[runner] cannot write the stop file ({exc}): terminating")
            grace_s = 0.0
        stopper = threading.Thread(
            target=self._see_it_stop, args=(proc, grace_s), name="capture-stopper", daemon=False
        )
        with self._lock:
            self._stopper = stopper
        stopper.start()
        return "Stopping\u2026"

    def _see_it_stop(self, proc: subprocess.Popen, grace_s: float) -> None:
        """Wait for ``proc`` to end; terminate it, then kill it, if it does not."""
        if self._ended_within(proc, grace_s):
            return
        self._log_line(
            proc, f"[runner] the capture did not stop within {grace_s:g} s: terminating it"
        )
        with contextlib.suppress(OSError):
            proc.terminate()
        if self._ended_within(proc, self.kill_grace_s):
            return
        self._log_line(proc, "[runner] the capture ignored the termination: killing it")
        with contextlib.suppress(OSError):
            proc.kill()
        self._ended_within(proc, self.kill_grace_s)

    @staticmethod
    def _ended_within(proc: subprocess.Popen, seconds: float) -> bool:
        try:
            proc.wait(timeout=max(0.0, seconds))
        except subprocess.TimeoutExpired:
            return False
        return True

    def wait(self, timeout: float | None = None) -> bool:
        """Wait for the capture to end; return whether it has.

        After :meth:`stop` this takes at most the two grace periods.
        """
        with self._lock:
            proc = self._proc
        if proc is None:
            return True
        if timeout is None:
            proc.wait()
            return True
        return self._ended_within(proc, timeout)
