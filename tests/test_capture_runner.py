"""Studio's handle on the capture process: start it, follow it, stop it."""

from __future__ import annotations

import json
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

from lfs_telemetry.app import capture_runner
from lfs_telemetry.app.capture_runner import (
    INSIM_CONNECTED,
    INSIM_WAITING,
    CaptureRunner,
    cli_launch_prefix,
)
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


def _rows(csv_file: Path) -> int:
    """Data rows of a telemetry CSV (no preamble, no header)."""
    lines = csv_file.read_text(encoding="utf-8").splitlines()
    return len([line for line in lines if not line.startswith("#")]) - 1


def _snapshot(live_file: Path) -> dict:
    """The live snapshot on disk now."""
    # The capture replaces the file ten times a second. On Windows a read
    # that lands on a replacement is refused for an instant; a reader has
    # to try again (Studio's own reader does).
    for _ in range(50):
        try:
            return json.loads(live_file.read_text(encoding="utf-8"))
        except (PermissionError, json.JSONDecodeError):
            time.sleep(0.02)
    return json.loads(live_file.read_text(encoding="utf-8"))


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


def test_the_workspace_gets_laps_and_nothing_else(tmp_path):
    workspace, runners = tmp_path / "laps", []
    for write_csv in (True, False, True):
        # Two copies of Studio may share the workspace, not what they tell their captures.
        runner = CaptureRunner(launcher=[sys.executable, "-c", "pass"])
        runner.start(workspace=workspace, stem="race", write_csv=write_csv)
        assert runner.wait(10.0)
        runners.append(runner)
    live = [Path(runner.status()["live_file"]) for runner in runners]
    assert len({path.parent for path in live}) == 3
    assert [runner._stop_file for runner in runners] == [p.with_name(".stop") for p in live]
    assert all(path.parent.is_dir() and workspace not in path.parents for path in live)
    assert Path(runners[0].status()["output"]) == workspace
    assert list(workspace.iterdir()) == []

    # The next capture of the same runner uses the same place, and it goes with it.
    runners[0].start(workspace=workspace)
    assert runners[0].wait(10.0) and Path(runners[0].status()["live_file"]) == live[0]
    runners[0]._work_dir.cleanup()
    runners[0].start(workspace=workspace)  # somebody emptied the temporary files
    assert runners[0].wait(10.0) and live[0].parent.is_dir()


def test_studio_records_laps_without_a_whole_session_file():
    record = lambda **asked: capture_runner._what_to_record(  # noqa: E731
        seconds=0, laps=0, warmup_laps=0, **{"include_out_lap": True, "write_csv": True, **asked}
    )
    assert record(per_lap=True) == ["--per-lap", "--no-aggregate", "--include-out-lap"]
    assert record(per_lap=True, include_out_lap=False)[:2] == ["--per-lap", "--no-aggregate"]
    # Without lap files the session file is the capture, and nothing asks to drop it.
    assert "--no-aggregate" not in record(per_lap=False)
    assert record(per_lap=True, write_csv=False) == ["--no-csv", "--wait-on-track"]


def test_the_lap_being_written_is_kept_when_the_capture_dies(tmp_path):
    """The child leaves a temporary lap file, as a killed capture does, and exits badly."""
    code = r"""
import sys
from pathlib import Path
folder = Path(sys.argv[sys.argv.index("capture") + 1]).parent
part = folder / "stint_20261225-101500_lap02.csv.part"
meta = '# meta {"kind": "lap", "lap_index": 2, "car": "XFG", "track": "BL1"}'
part.write_text("# lfs-telemetry telemetry schema=3\n" + meta.ljust(399) + "\n"
                "time_ms,speed\n1000,10\n1010,11\n1020,", encoding="utf-8", newline="")
sys.exit(3)
"""
    runner = CaptureRunner(launcher=[sys.executable, "-c", code])
    runner.start(workspace=tmp_path)
    assert runner.wait(10.0)
    _until(lambda: runner.status()["exit_code"] is not None, 5, "the exit code")
    final = runner.status()
    (lap,) = (p for p in tmp_path.rglob("*") if p.is_file())
    assert lap.name == "stint_20261225-101500_XFG_BL1_lap02.csv"
    assert lap.parent == tmp_path / "BL1" / "XFG" / "2026-12-25 10-15-00"
    assert final["exit_code"] == 3 and _rows(lap) == 2
    # The list of laps is told of it like of any other.
    assert (final["lap_files"], final["laps"], final["partial_laps"]) == (1, 0, 1)
    assert final["last_lap_file"] == str(lap) and final["output"] == str(lap.parent)
    assert "[runner] kept 1 unfinished lap file(s)" in final["log"]
    assert final["log"].index("[runner] kept 1 unfinished lap file(s)") < final["log"].index(
        "[runner] process exited (code=3)"
    )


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


def test_a_capture_started_from_studio_passes_the_telemetry_on(tmp_path):
    """Crew Chief listens where LFS used to send: the capture repeats what it gets.

    The whole way: the settings of Studio, the command line, a real capture
    process, real datagrams. LFS is not running, so the capture is still
    waiting for InSim, and it passes the packets on all the same.
    """
    outsim, outgauge = _free_port(socket.SOCK_DGRAM), _free_port(socket.SOCK_DGRAM)
    crew_chief = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    crew_chief.bind(("127.0.0.1", 0))
    crew_chief.settimeout(0.5)
    runner = CaptureRunner()
    runner.start(
        workspace=tmp_path,
        insim_port=_free_port(socket.SOCK_STREAM),  # nothing listens there
        outsim_port=outsim,
        outgauge_port=outgauge,
        forward_outsim=[str(crew_chief.getsockname()[1])],
    )
    live_file = Path(runner.status()["live_file"])
    packet = b"LFST" + bytes(range(200)) + bytes(76)  # 280 bytes, like OutSim Opts 1ff
    got = b""
    try:
        _until(lambda: live_file.exists() or not runner.running, 90, "the capture to start")
        assert runner.running, _log(runner)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as lfs:
            for _ in range(40):  # the ports are bound a moment after the file appears
                lfs.sendto(packet, ("127.0.0.1", outsim))
                try:
                    got = crew_chief.recv(4096)
                    break
                except TimeoutError:
                    continue
    finally:
        crew_chief.close()
        runner.stop()
        if not runner.wait(5.0) and runner._proc is not None:
            runner._proc.kill()

    assert got == packet, _log(runner)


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


# ---------------------------------------------------------------------------
# End to end: a real capture process against a scripted LFS
# ---------------------------------------------------------------------------


async def _eventually(condition, timeout_s: float, what: str) -> None:
    """Like ``_until``, without holding the event loop the scripted LFS runs on."""
    import asyncio

    deadline = time.monotonic() + timeout_s
    while not condition():
        if time.monotonic() > deadline:
            raise AssertionError(f"timed out waiting for {what}")
        await asyncio.sleep(0.02)


async def test_a_real_capture_tells_studio_what_happens_to_it(tmp_path):
    """Process, pipes, InSim over TCP and telemetry over UDP: nothing stands in.

    The runner starts the real command, which connects to a scripted InSim,
    receives OutSim and OutGauge datagrams and is stopped. What Studio shows
    comes from the events of the capture; the live snapshot is there from
    before LFS answers until after the capture has gone.
    """
    import asyncio

    from tests._fake_insim import FakeInSim, is_npl, is_rst, is_sta
    from tests._wire import TINY
    from tests.test_live_udp import outgauge_pack, outsim_pack2, send_udp

    on_tiny = {
        TINY["TINY_SST"]: lambda req_i: [is_sta(req_i=req_i, view_plid=1)],
        TINY["TINY_NPL"]: lambda req_i: [is_npl(1, req_i=req_i)],
        TINY["TINY_RST"]: lambda req_i: [is_rst(req_i=req_i)],
    }
    outsim, outgauge = _free_port(socket.SOCK_DGRAM), _free_port(socket.SOCK_DGRAM)
    insim_port = _free_port(socket.SOCK_STREAM)
    runner = CaptureRunner()
    runner.start(
        workspace=tmp_path, insim_port=insim_port, outsim_port=outsim, outgauge_port=outgauge
    )
    live_file = Path(runner.status()["live_file"])
    try:
        # LFS is not running yet: the capture waits, and says so.
        await _eventually(
            lambda: runner.status()["insim"] == INSIM_WAITING or not runner.running,
            90,
            "the capture to wait for LFS",
        )
        assert runner.running, _log(runner)
        await _eventually(live_file.exists, 10, "the first live snapshot")
        waiting = _snapshot(live_file)
        assert waiting["insim_connected"] is False and waiting["armed"] is False

        # LFS starts.
        lfs = FakeInSim(on_tiny=on_tiny)
        lfs.port = insim_port
        async with lfs:
            await _eventually(
                lambda: runner.status()["insim"] == INSIM_CONNECTED, 20, "the insim_connected event"
            )
            assert runner.status()["armed"] is False

            # The car drives: 22 m/s in the datagrams, well over the arming speed.
            async def drive() -> None:
                for time_ms in range(10_000, 14_000, 10):
                    send_udp(outsim, outsim_pack2(time_ms))
                    send_udp(outgauge, outgauge_pack(time_ms))
                    if time_ms % 50 == 0:
                        await asyncio.sleep(0.005)

            driving = asyncio.ensure_future(drive())
            await _eventually(lambda: runner.status()["armed"], 20, "the armed event")
            await _eventually(lambda: runner.status()["samples"] >= 200, 20, "a progress event")
            live = _snapshot(live_file)
            assert live["insim_connected"] is True and live["armed"] is True
            assert live["view_rpm"] == 5000.0 and live["track"] == "BL1"
            await driving

            assert runner.stop() == "Stopping\u2026"
            await _eventually(lambda: not runner.running, 10, "the capture to stop")
    finally:
        if runner.running:
            runner._proc.kill()

    _until(lambda: runner.status()["exit_code"] is not None, 5, "the exit code")
    final = runner.status()
    assert final["exit_code"] == 0 and final["finished"] and final["error"] == "", _log(runner)
    # 400 pairs were sent. UDP gives no promise, and a busy machine dropped
    # four of them once: what must hold is that Studio counts what was written.
    samples = final["samples"]
    assert 300 <= samples <= 400
    assert final["partial_laps"] == 1, "the piece that was driven got its lap file"
    # Studio records laps only: no file holds the whole run a second time, and
    # nothing else is left in the workspace.
    folder = Path(final["output"])
    (lap,) = (p for p in tmp_path.rglob("*") if p.is_file())
    assert folder == lap.parent and folder.parent == tmp_path / "BL1" / "XFG"
    assert re.fullmatch(r"\d{4}-\d\d-\d\d \d\d-\d\d-\d\d", folder.name)
    assert re.fullmatch(r"stint_\d{8}-\d{6}_XFG_BL1_lap00\.csv", lap.name)
    assert _rows(lap) == samples
    assert _snapshot(live_file)["capture_ended"] is True
    assert "armed: car moving" in _log(runner)


def test_studio_can_add_a_line_of_its_own_to_the_log():
    """What the bar has to say of Crew Chief stands next to what the capture says."""
    runner = CaptureRunner(log_lines=2)
    for line in ("one", "two", "[crew chief] opened with LFS chosen"):
        runner.note(line)
    state = runner.status()
    assert state["log"] == ["two", "[crew chief] opened with LFS chosen"]
    assert state["log_total"] == 3 and not state["running"]
