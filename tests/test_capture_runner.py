"""Studio's handle on the capture process: start it, follow it, stop it."""

from __future__ import annotations

import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

from lfs_telemetry.app.capture_runner import INSIM_WAITING, CaptureRunner, cli_launch_prefix
from lfs_telemetry.telemetry.live import UdpPortInUseError, open_udp_listener

# A stand-in for the capture that obeys nothing but the operating system.
DEAF_CHILD = "import time\nprint('up', flush=True)\nwhile True:\n    time.sleep(0.05)\n"
# The same, deaf to a polite termination too (POSIX: SIGTERM can be ignored).
STUBBORN_CHILD = "import signal\nsignal.signal(signal.SIGTERM, signal.SIG_IGN)\n" + DEAF_CHILD


def _free_port(kind: int) -> int:
    """A port of ``kind`` (UDP or TCP) nobody listens on right now."""
    with socket.socket(socket.AF_INET, kind) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _until(condition, timeout_s: float, what: str) -> None:
    deadline = time.monotonic() + timeout_s
    while not condition():
        if time.monotonic() > deadline:
            raise AssertionError(f"timed out waiting for {what}")
        time.sleep(0.02)


def _log(runner: CaptureRunner) -> str:
    return "\n".join(runner.status()["log"])


def _start_child(tmp_path: Path, code: str, **waits: float) -> CaptureRunner:
    runner = CaptureRunner(launcher=[sys.executable, "-c", code], **waits)
    runner.start(workspace=tmp_path)
    _until(lambda: "up" in runner.status()["log"], 60, "the child to start")
    return runner


# ---------------------------------------------------------------------------
# Starting
# ---------------------------------------------------------------------------


def test_cli_launch_prefix_matches_the_runtime():
    assert cli_launch_prefix(frozen=False) == ["-m", "lfs_telemetry"]
    assert cli_launch_prefix(frozen=True) == ["--cli"]


@pytest.mark.parametrize("module", ["lfs_telemetry", "lfs_telemetry.cli"])
def test_capture_help_runs_through_python_dash_m(module):
    """Studio spawns ``python -m lfs_telemetry capture ...``; it must start."""
    proc = subprocess.run(
        [sys.executable, "-m", module, "capture", "--help"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    assert "--insim-host" in proc.stdout


# ---------------------------------------------------------------------------
# Stopping
# ---------------------------------------------------------------------------


def test_stop_ends_a_capture_that_is_still_waiting_for_lfs(tmp_path):
    """ERR-43: Stop did nothing until InSim had connected.

    LFS is not running: the capture retries the InSim connection for ever.
    Asked to stop, it must end within 3 s and give the UDP ports back.
    """
    outsim, outgauge = _free_port(socket.SOCK_DGRAM), _free_port(socket.SOCK_DGRAM)
    runner = CaptureRunner()
    runner.start(
        workspace=tmp_path,
        insim_port=_free_port(socket.SOCK_STREAM),  # nothing listens there
        outsim_port=outsim,
        outgauge_port=outgauge,
    )
    live_file = Path(runner.status()["live_file"])
    try:
        # The capture publishes its snapshot from its first moment: the
        # file tells that the process is up and waiting.
        _until(lambda: live_file.exists() or not runner.running, 90, "the capture to start")
        assert runner.running, _log(runner)
        with pytest.raises(UdpPortInUseError):
            open_udp_listener("127.0.0.1", outsim, "OutSim")
        # What the capture said on its event channel: it waits for LFS.
        _until(lambda: runner.status()["insim"] == INSIM_WAITING, 10, "the insim_waiting event")
        assert runner.status()["armed"] is False

        asked_at = time.monotonic()
        assert runner.stop() == "Stopping\u2026"
        ended = runner.wait(3.0)
        took_s = time.monotonic() - asked_at
    finally:
        if runner.running:
            runner._proc.kill()

    assert ended, f"still running {took_s:.1f} s after Stop:\n{_log(runner)}"
    assert took_s < 3.0
    _until(lambda: runner.status()["exit_code"] is not None, 5, "the exit code")
    assert runner.status()["exit_code"] == 0, _log(runner)
    assert "stop-file detected" in _log(runner)
    assert "terminating" not in _log(runner), "it stopped by itself"
    final = runner.status()
    assert final["finished"] is True and final["error"] == ""
    assert final["insim"] == INSIM_WAITING and final["lap_files"] == 0
    assert not any(line.startswith("{") for line in final["log"]), "events are not text"
    for port, name in ((outsim, "OutSim"), (outgauge, "OutGauge")):
        open_udp_listener("127.0.0.1", port, name).close()  # free again


def test_a_capture_that_ignores_the_stop_file_is_terminated(tmp_path):
    """The sentinel is a request; a child that does not read it must still go."""
    runner = _start_child(tmp_path, DEAF_CHILD, stop_grace_s=0.3, kill_grace_s=2.0)

    assert runner.stop() == "Stopping\u2026"
    assert runner.stop() == "Stopping\u2026", "asking twice is the same as asking once"

    assert runner.wait(10.0), _log(runner)
    assert not runner.running
    _until(lambda: runner.status()["exit_code"] is not None, 5, "the exit code")
    assert runner.status()["exit_code"] != 0
    assert "did not stop within 0.3 s: terminating it" in _log(runner)
    assert runner.stop() == "Not running"


@pytest.mark.skipif(
    sys.platform == "win32", reason="Windows has no termination a process can ignore"
)
def test_a_capture_that_ignores_the_termination_is_killed(tmp_path):
    runner = _start_child(tmp_path, STUBBORN_CHILD, stop_grace_s=0.2, kill_grace_s=0.3)

    runner.stop()

    assert runner.wait(10.0), _log(runner)
    assert "ignored the termination: killing it" in _log(runner)


def test_a_stop_file_that_cannot_be_written_means_termination_at_once(tmp_path):
    runner = _start_child(tmp_path, DEAF_CHILD, stop_grace_s=60.0, kill_grace_s=2.0)
    blocker = tmp_path / "not-a-folder"
    blocker.write_text("", encoding="utf-8")
    runner._stop_file = blocker / ".stop"  # its folder is a file

    assert runner.stop() == "Stopping\u2026"

    assert runner.wait(10.0), _log(runner)
    assert "cannot write the stop file" in _log(runner)


def test_a_new_capture_can_start_once_the_old_one_was_stopped(tmp_path):
    """Start used to be refused for ever after a Stop that did nothing."""
    runner = _start_child(tmp_path, DEAF_CHILD, stop_grace_s=0.2, kill_grace_s=2.0)
    assert runner.start(workspace=tmp_path) == "Already running"
    runner.stop()
    assert runner.wait(10.0)

    try:
        assert runner.start(workspace=tmp_path).startswith("Started: ")
        _until(lambda: "up" in runner.status()["log"], 60, "the second child")
        assert "terminating" not in _log(runner), "the log is that of the new capture"
    finally:
        runner.stop()
        assert runner.wait(10.0)


def test_stop_without_a_capture():
    runner = CaptureRunner()

    assert runner.stop() == "Not running"
    assert runner.wait(0.1) is True
