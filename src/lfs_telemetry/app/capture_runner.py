"""Run ``lfs-telemetry capture`` as a managed background subprocess.

Used by the capture bar of Studio so the user can configure InSim
host/ports and start / stop a capture without leaving the application.
Each lap goes to the workspace Studio is browsing, in the folder of its
circuit, its car and its stint (:mod:`lfs_telemetry.telemetry.lap_folders`),
and the catalog picks it up there. What the capture and Studio say to each
other while it runs (the live snapshot, the request to stop) is in a temporary
folder of the runner: the workspace holds laps and nothing else.

The subprocess runs the same packaged executable (``sys.executable``)
with the hidden ``--cli`` switch, which delegates to
``lfs_telemetry.cli.main``. That keeps the canonical capture pipeline as
the single source of truth (per-lap slicing, lap numbering…) instead of
duplicating it inside Studio.

Following the capture
---------------------
The capture tells what happens to it on two channels, and the runner
keeps them apart:

* its standard output carries the *events*: one line of JSON each
  (``--status-events``; the format and the vocabulary are in
  :mod:`lfs_telemetry.capture.status`). The runner folds them into a
  :class:`CaptureProgress` as they arrive: is InSim connected, is the
  capture armed, how many lap files are on disk, what went wrong. That
  is what Studio shows; nothing is read back out of text;
* its standard error carries the text for people, which the runner keeps
  as a log of the last few hundred lines for Studio's capture log to display.

They are two pipes, each drained by its own thread, so a burst of text
can neither delay nor garble an event, and a log that rotates loses no
state.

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
import json
import os
import subprocess
import sys
import tempfile
import threading
from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from ..telemetry.constants import (
    INSIM_DEFAULT_PORT,
    OUTGAUGE_DEFAULT_PORT,
    OUTSIM_DEFAULT_PORT,
)
from ..telemetry.lap_files import recover_unfinished_laps
from ..telemetry.lap_folders import LIVE_FILE, STOP_FILE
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


#: ``CaptureProgress.insim``: no InSim event yet (the capture is starting,
#: or runs without InSim).
INSIM_UNKNOWN = ""
#: The capture waits for LFS to accept the connection.
INSIM_WAITING = "waiting"
INSIM_CONNECTED = "connected"
#: The connection dropped; the capture reconnects by itself.
INSIM_LOST = "lost"


@dataclass
class CaptureProgress:
    """What the events of a capture say about it so far.

    Built by feeding every event to :meth:`apply`, in order. It holds
    counts and states only, so it stays right however long the capture
    runs.
    """

    #: State of the InSim connection: one of the ``INSIM_*`` values.
    insim: str = INSIM_UNKNOWN
    #: The car has moved and samples are being recorded.
    armed: bool = False
    #: Samples taken, as of the last progress report.
    samples: int = 0
    #: Lap files on disk: complete laps, other pieces (the run to the first
    #: finish crossing, the lap cut by Stop), and both together.
    laps: int = 0
    partial_laps: int = 0
    lap_files: int = 0
    #: Path of the newest lap file.
    last_lap_file: str = ""
    #: What went wrong, in the words of the capture; empty if nothing did.
    error: str = ""
    #: The capture said its last word (the ``finished`` event).
    finished: bool = False
    #: Events seen.
    events: int = 0

    def apply(self, event: Mapping[str, Any]) -> None:
        """Take one event of the channel (a decoded line)."""
        name = str(event.get("event") or "")
        data = event.get("data")
        if not isinstance(data, Mapping):
            data = {}
        self.events += 1
        if name == "insim_waiting":
            self.insim = INSIM_WAITING
        elif name == "insim_connected":
            self.insim = INSIM_CONNECTED
        elif name == "insim_lost":
            self.insim = INSIM_LOST
        elif name == "armed":
            self.armed = True
        elif name == "progress":
            self.samples = _as_int(data.get("samples"), self.samples)
        elif name == "lap_written":
            self.lap_files += 1
            if data.get("complete"):
                self.laps += 1
            else:
                self.partial_laps += 1
            self.last_lap_file = str(data.get("path") or "")
        elif name == "finished":
            self.finished = True
            self.samples = _as_int(data.get("samples"), self.samples)
        if event.get("level") == "error":
            self.error = str(event.get("text") or name)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _as_int(value: Any, default: int) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else default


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
        self._progress = CaptureProgress()
        # Lines ever put in the log: tells a reader whether it changed.
        self._log_total = 0
        self._lock = threading.Lock()
        self._log: deque[str] = deque(maxlen=log_lines)
        self._exit_code: int | None = None
        self._cmd_str: str = ""
        self._out_path: Path | None = None
        self._laps_dir: Path | None = None
        # Made by the first capture, and gone with the runner or at exit.
        self._work_dir: tempfile.TemporaryDirectory[str] | None = None
        self._stop_file: Path | None = None
        self._live_file: Path | None = None

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    @property
    def running(self) -> bool:
        with self._lock:
            return self._proc is not None and self._proc.poll() is None

    @property
    def last_lap_file(self) -> str:
        """Path of the newest lap file of the capture; empty until there is one."""
        with self._lock:
            return self._progress.last_lap_file

    def status(self) -> dict:
        """The state of the capture now.

        ``running``, ``exit_code`` (``None`` until the process has ended),
        ``log`` (the last lines of its text), ``log_total`` (lines ever
        logged), ``cmd``, ``output`` and ``live_file`` describe the
        process; the rest are the fields of :class:`CaptureProgress`,
        which come from its events. ``output`` is the folder of the newest
        lap, and the workspace until there is one.
        """
        with self._lock:
            running = self._proc is not None and self._proc.poll() is None
            output = self._out_path
            if self._laps_dir is not None and self._progress.last_lap_file:
                output = Path(self._progress.last_lap_file).parent
            return {
                **self._progress.as_dict(),
                "running": running,
                "exit_code": self._exit_code,
                "log": list(self._log),
                "log_total": self._log_total,
                "cmd": self._cmd_str,
                "output": str(output) if output else "",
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
        forward_outsim: Sequence[str] = (),
        forward_outgauge: Sequence[str] = (),
    ) -> str:
        if self.running:
            return "Already running"
        workspace = Path(workspace)
        workspace.mkdir(parents=True, exist_ok=True)

        safe_stem = safe_token(stem, extra_allowed="-_") if stem else "stint"
        if safe_stem == "unknown":
            safe_stem = "stint"
        # The command wants the path of a session file. Only a capture without
        # lap files writes to it: the others put each lap in its own folder of
        # the workspace, or record nothing at all.
        out_path = workspace / f"{safe_stem}_{timestamp_tag()}.csv"
        laps_dir = workspace if write_csv and per_lap else None
        argv: list[str] = ["capture", str(out_path)]
        shown = laps_dir or out_path
        if laps_dir is not None:
            # Each stint gives its laps their time, car and track once.
            argv += [f"--lap-stem={safe_stem}", "--lap-folders"]
        argv += [
            "--insim-host",
            str(insim_host or "127.0.0.1"),
            "--insim-port",
            str(int(insim_port)),
            "--outsim-port",
            str(int(outsim_port)),
            "--outgauge-port",
            str(int(outgauge_port)),
            # The events of the capture, one JSON line each, on its stdout.
            "--status-events",
        ]
        # Other programs that want the telemetry too (LFS sends it to one
        # port only): the capture passes on what it receives.
        for target in forward_outsim:
            argv += ["--forward-outsim", str(target)]
        for target in forward_outgauge:
            argv += ["--forward-outgauge", str(target)]
        argv += _what_to_record(
            seconds=seconds,
            laps=laps,
            warmup_laps=warmup_laps,
            per_lap=per_lap,
            include_out_lap=include_out_lap,
            write_csv=write_csv,
        )

        if self._work_dir is None:
            self._work_dir = tempfile.TemporaryDirectory(
                prefix="lfs-race-engineer-", ignore_cleanup_errors=True
            )
        work_dir = Path(self._work_dir.name)
        work_dir.mkdir(exist_ok=True)

        # Sentinel file used by stop(): when the GUI parent has no
        # console (PyInstaller windowed exe), GenerateConsoleCtrlEvent
        # fails with WinError 6, so we fall back to a file the child
        # polls.
        stop_file = work_dir / STOP_FILE
        with contextlib.suppress(OSError):
            stop_file.unlink()
        argv += ["--stop-file", str(stop_file)]

        # Live snapshot file (consumed by the Studio Live tab to drive
        # the in-game-style overlay). The CLI refreshes it at ~10 Hz.
        live_file = work_dir / LIVE_FILE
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
            self._log_total = 0
            self._progress = CaptureProgress()
            self._exit_code = None
            self._cmd_str = " ".join(cmd)
            self._out_path = shown
            self._laps_dir = laps_dir
            self._stop_file = stop_file
            self._live_file = live_file
            self._stopper = None
            self._proc = None  # if the launch fails, nothing is running
            self._proc = proc = subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=creationflags,
            )
            events = threading.Thread(
                target=self._pump_events, args=(proc,), name="capture-events", daemon=True
            )
            self._reader = threading.Thread(
                target=self._pump_log, args=(proc, events), name="capture-log", daemon=True
            )
            events.start()
            self._reader.start()

        return f"Started: {out_path.name}"

    def _pump_events(self, proc: subprocess.Popen) -> None:
        """Read the event channel of ``proc`` (its stdout) until it closes."""
        if proc.stdout is None:
            return
        try:
            for line in proc.stdout:
                line = line.rstrip("\r\n")
                if not line:
                    continue
                event = _decode_event(line)
                if event is None:
                    # Not an event: something printed to stdout. Keep it.
                    self._log_line(proc, line)
                    continue
                with self._lock:
                    if self._proc is proc:
                        self._progress.apply(event)
        except Exception as exc:
            self._log_line(proc, f"[runner] event reader error: {exc}")

    def _pump_log(self, proc: subprocess.Popen, events: threading.Thread) -> None:
        """Read the text of ``proc`` (its stderr), then note how it ended."""
        try:
            if proc.stderr is not None:
                for line in proc.stderr:
                    self._log_line(proc, line.rstrip("\r\n"))
        except Exception as exc:
            self._log_line(proc, f"[runner] reader error: {exc}")
        finally:
            code = proc.wait()
            # The last events first: whoever sees the exit code sees the
            # whole story of the capture.
            events.join(timeout=5.0)
            with self._lock:
                # A reader that outlives its capture must not write into
                # the state of the next one.
                if self._proc is proc:
                    # A capture that was killed leaves the lap it was writing as a
                    # temporary file. With no whole-session file it is the only copy.
                    kept = (
                        recover_unfinished_laps(self._laps_dir, in_folders=True)
                        if self._laps_dir
                        else []
                    )
                    if kept:
                        self._log.append(f"[runner] kept {len(kept)} unfinished lap file(s)")
                        self._log_total += 1
                        self._progress.partial_laps += len(kept)
                        self._progress.lap_files += len(kept)
                        self._progress.last_lap_file = str(kept[-1])
                    self._exit_code = code
                    self._log.append(f"[runner] process exited (code={code})")
                    self._log_total += 1

    def note(self, line: str) -> None:
        """Add a line of Studio's own to the log of the capture."""
        with self._lock:
            self._log.append(line)
            self._log_total += 1

    def _log_line(self, proc: subprocess.Popen, line: str) -> None:
        with self._lock:
            if self._proc is proc:
                self._log.append(line)
                self._log_total += 1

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


def _what_to_record(
    *,
    seconds: float,
    laps: int,
    warmup_laps: int,
    per_lap: bool,
    include_out_lap: bool,
    write_csv: bool,
) -> list[str]:
    """The options of ``capture`` about its limits and its files.

    Only combinations the command accepts: it refuses the ones that
    contradict each other (see ``cli.capture.check_arguments``).
    """
    argv: list[str] = []
    if seconds and seconds > 0:
        argv += ["--seconds", str(float(seconds))]
    if laps and laps > 0:
        argv += ["--laps", str(int(laps))]
    if not write_csv:
        # Nothing is written, so nothing about files is asked for. The
        # capture still waits for LFS, however long it takes.
        return [*argv, "--no-csv", "--wait-on-track"]
    if per_lap:
        # The laps are the capture. A whole-session file would hold every row twice.
        argv += ["--per-lap", "--no-aggregate"]
    if per_lap and include_out_lap:
        # Keeps every piece driven, and waits for LFS and for the car.
        return [*argv, "--include-out-lap"]
    argv += ["--wait-on-track"]
    if warmup_laps and warmup_laps > 0 and (per_lap or laps > 0):
        argv += ["--warmup-laps", str(int(warmup_laps))]
    return argv


def _decode_event(line: str) -> dict[str, Any] | None:
    """The event in one line of the event channel, or ``None`` if it is none."""
    if not line.startswith("{"):
        return None
    try:
        event = json.loads(line)
    except ValueError:
        return None
    if not isinstance(event, dict) or not isinstance(event.get("event"), str):
        return None
    return event
