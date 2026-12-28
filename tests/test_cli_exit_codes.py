"""Exit codes, signals, time limits and standard streams of the command line (ERR-57).

A capture that failed (a UDP port that was taken) used to exit with 0;
the Ctrl+C handler of ``capture`` was installed for every subcommand, so
Ctrl+C did nothing in the others; ``--seconds`` and ``calibrate
--timeout`` were only looked at when a sample arrived, so without
telemetry they never fired; a pipe closed by the parent made every
``print`` raise, and the files were not closed; ``--outsim-opts 1ff``,
as written in ``cfg.txt``, was rejected.
"""

from __future__ import annotations

import json
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from lfs_telemetry.capture import CaptureOptions, CaptureSession, StatusReporter
from lfs_telemetry.cli import _common, _state, main
from lfs_telemetry.cli import calibrate as calibrate_cli
from lfs_telemetry.cli import reslice as reslice_cli
from lfs_telemetry.cli._common import (
    EXIT_FAILED,
    EXIT_INTERRUPTED,
    EXIT_NO_DATA,
    EXIT_OK,
    EXIT_USAGE,
    _request_stop,
    _ResilientTextStream,
    hex_flags,
    protected_std_streams,
    stop_signals,
)
from lfs_telemetry.telemetry.protocol.insim import InSimHandshakeError
from tests._capture_sim import Drive, FakeLive, data_rows, make_sample, new_context


def _free_udp_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _ports() -> list[str]:
    """Options that keep a real listener off the ports of a running LFS."""
    return ["--outsim-port", str(_free_udp_port()), "--outgauge-port", str(_free_udp_port())]


# ---------------------------------------------------------------------------
# Exit codes of capture
# ---------------------------------------------------------------------------


def test_a_udp_port_that_is_taken_is_a_failure(tmp_path, capsys):
    """It exited with 0 after "aborted": Studio showed a normal end."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as holder:
        if sys.platform == "win32":
            holder.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        holder.bind(("127.0.0.1", 0))
        taken = holder.getsockname()[1]
        out = tmp_path / "stint.csv"

        code = main(
            [
                "capture",
                str(out),
                "--outsim-port",
                str(taken),
                "--outgauge-port",
                str(_free_udp_port()),
            ]
        )

    assert code == EXIT_FAILED
    err = capsys.readouterr().err
    assert f"aborted: UdpPortInUseError: UDP port {taken} (OutSim)" in err
    assert "capture finished: 0 samples, 0 complete lap(s) (exit code 1)" in err
    assert not out.exists()


def test_a_capture_that_recorded_its_time_exits_with_0(tmp_path, monkeypatch):
    drive = Drive(ctx=new_context())
    drive.run(50)
    drive.do(lambda: time.sleep(0.25))
    drive.run(500)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    assert main(["capture", str(out), "--seconds", "0.2", "--insim-host", "127.0.0.1"]) == EXIT_OK

    assert len(data_rows(out)) == 11


def test_the_time_limit_holds_without_a_single_sample(tmp_path, capsys):
    """``--seconds`` was only looked at when a sample came: without LFS, never."""
    out = tmp_path / "stint.csv"
    started = time.monotonic()

    code = main(["capture", str(out), "--seconds", "0.5", *_ports()])

    took_s = time.monotonic() - started
    assert code == EXIT_NO_DATA
    assert 0.45 <= took_s < 10.0  # on time, give or take a busy machine
    err = capsys.readouterr().err
    assert "time limit of 0.5 s reached" in err
    assert "no telemetry was received" in err
    assert "(exit code 3)" in err
    assert not out.exists()


def test_capture_seconds_2_without_lfs_ends_in_about_two_seconds_and_not_with_0(tmp_path):
    """The acceptance of ERR-57, on a real process."""
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "lfs_telemetry",
            "capture",
            str(tmp_path / "stint.csv"),
            "--seconds",
            "2",
            "--status-events",
            *_ports(),
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )

    assert proc.returncode == EXIT_NO_DATA, proc.stderr
    events = {}
    for line in proc.stdout.splitlines():
        event = json.loads(line)
        events[event["event"]] = event
    # ``t`` counts from the start of the capture: the limit fired on time.
    # (The upper bound leaves room for a busy machine: 2.1 s is typical.)
    assert 2.0 <= events["time_limit"]["t"] < 4.0, events["time_limit"]
    assert events["no_data"]["level"] == "error"
    assert events["finished"]["data"]["exit_code"] == EXIT_NO_DATA


class _Clock:
    def __init__(self) -> None:
        self.now = 50.0

    def __call__(self) -> float:
        return self.now


def test_the_time_limit_of_a_capture_that_waits_counts_from_the_moment_the_car_moves(tmp_path):
    clock = _Clock()
    session = CaptureSession(
        CaptureOptions(output=tmp_path / "s.csv", seconds=10.0, wait_on_track=True),
        status=StatusReporter(open(tmp_path / "log.txt", "w", encoding="utf-8")),  # noqa: SIM115
        clock=clock,
    )
    session.begin()

    clock.now += 600.0  # ten minutes on the grid
    session.handle_sample(make_sample(0, speed_ms=0.0))
    assert not session.time_is_up()

    session.handle_sample(make_sample(10, speed_ms=20.0))  # it moves: armed
    clock.now += 9.9
    assert not session.time_is_up()
    clock.now += 0.2
    assert session.time_is_up() and session.reached_time_limit
    session.finish()


def test_the_time_limit_of_a_plain_capture_counts_from_its_start(tmp_path):
    clock = _Clock()
    session = CaptureSession(
        CaptureOptions(output=tmp_path / "s.csv", seconds=10.0),
        status=StatusReporter(open(tmp_path / "log.txt", "w", encoding="utf-8")),  # noqa: SIM115
        clock=clock,
    )
    session.begin()

    clock.now += 9.9
    assert not session.time_is_up()
    clock.now += 0.2
    assert session.time_is_up()
    session.finish()


def test_no_time_limit_never_ends_the_capture(tmp_path):
    clock = _Clock()
    session = CaptureSession(CaptureOptions(output=tmp_path / "s.csv"), clock=clock)
    session.begin()
    clock.now += 1e6

    assert not session.time_is_up()
    session.finish()


# ---------------------------------------------------------------------------
# Signals
# ---------------------------------------------------------------------------


def _capture_until_signalled(tmp_path, monkeypatch, signum: int) -> tuple[int, Path]:
    """Run a capture that receives 20 samples and is then sent ``signum``.

    The signal is only raised once the capture is running (the script of
    the drive does it), from another thread, a moment after LFS has gone
    silent: before that the handler of the test runner would get it.
    """
    timers: list[threading.Timer] = []

    def signal_soon() -> None:
        timers.append(threading.Timer(0.15, signal.raise_signal, args=(signum,)))
        timers[-1].start()

    drive = Drive(ctx=new_context())
    drive.run(100)
    drive.do(signal_soon)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx, hang=True)  # then LFS goes silent
    out = tmp_path / "stint.csv"
    try:
        code = main(["capture", str(out), "--insim-host", "127.0.0.1"])
    finally:
        for timer in timers:
            timer.cancel()
            timer.join()
    return code, out


def test_ctrl_c_stops_a_capture_cleanly(tmp_path, monkeypatch, capsys):
    before = signal.getsignal(signal.SIGINT)

    code, out = _capture_until_signalled(tmp_path, monkeypatch, signal.SIGINT)

    assert code == EXIT_OK
    assert len(data_rows(out)) == 20, "the file was closed with every row"
    err = capsys.readouterr().err
    assert "stop requested" in err and "stopped by user" in err
    assert signal.getsignal(signal.SIGINT) is before, "the handler is put back"


def test_a_termination_request_stops_a_capture_cleanly(tmp_path, monkeypatch):
    """What ``CaptureRunner.stop()`` sends on POSIX when the stop file is ignored."""
    code, out = _capture_until_signalled(tmp_path, monkeypatch, signal.SIGTERM)

    assert code == EXIT_OK
    assert len(data_rows(out)) == 20


@pytest.mark.skipif(sys.platform != "win32", reason="Ctrl+Break is a Windows console event")
def test_ctrl_break_stops_a_capture_cleanly(tmp_path, monkeypatch):
    code, out = _capture_until_signalled(tmp_path, monkeypatch, signal.SIGBREAK)

    assert code == EXIT_OK
    assert len(data_rows(out)) == 20


def test_the_stop_handler_is_only_there_while_a_capture_runs():
    before = {name: signal.getsignal(getattr(signal, name)) for name in ("SIGINT", "SIGTERM")}

    with stop_signals():
        assert signal.getsignal(signal.SIGINT) is _request_stop
        assert signal.getsignal(signal.SIGTERM) is _request_stop

    assert {name: signal.getsignal(getattr(signal, name)) for name in before} == before


def test_ctrl_c_interrupts_calibrate(monkeypatch, tmp_path, capsys):
    """The capture's handler used to swallow it: calibrate could not be stopped."""
    seen = []

    class Interrupted:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self):
            seen.append(signal.getsignal(signal.SIGINT))
            raise KeyboardInterrupt

        async def __aexit__(self, *exc) -> bool:
            return False

    monkeypatch.setattr(calibrate_cli, "LiveTelemetry", Interrupted)

    code = main(["calibrate", "--store", str(tmp_path / "cars.json")])

    assert code == EXIT_INTERRUPTED
    assert "[calibrate] interrupted" in capsys.readouterr().err
    assert seen and seen[0] is not _request_stop, "no stop handler outside capture"


def test_ctrl_c_interrupts_reslice(monkeypatch, tmp_path, capsys):
    src = tmp_path / "stint.csv"
    src.write_text("time_ms\n0\n", encoding="utf-8")

    def interrupted(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(reslice_cli, "reslice_csv", interrupted)

    assert main(["reslice", str(src)]) == EXIT_INTERRUPTED
    assert "[reslice] interrupted" in capsys.readouterr().err


def test_a_stop_request_cannot_fail_on_a_dead_stderr(monkeypatch):
    class Dead:
        def write(self, text):
            raise OSError(22, "Invalid argument")

    monkeypatch.setattr(sys, "stderr", Dead())
    monkeypatch.setattr(_state, "STOP_REQUESTED", False)

    _request_stop(signal.SIGINT, None)

    assert _state.STOP_REQUESTED is True


# ---------------------------------------------------------------------------
# calibrate --timeout
# ---------------------------------------------------------------------------


def test_calibrate_gives_up_on_time_when_no_telemetry_arrives(tmp_path, capsys):
    """Its deadline was looked at when a sample came: without LFS it waited for ever."""
    started = time.monotonic()

    code = main(
        ["calibrate", "--timeout", "0.4", "--store", str(tmp_path / "cars.json"), *_ports()]
    )

    took_s = time.monotonic() - started
    assert code == EXIT_FAILED
    assert 0.35 <= took_s < 10.0
    err = capsys.readouterr().err
    assert "timeout — no telemetry received in 0.4 s" in err
    assert not (tmp_path / "cars.json").exists()


def test_calibrate_says_when_the_car_never_came_to_rest(monkeypatch, tmp_path, capsys):
    import asyncio

    class Driving:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc) -> bool:
            return False

        async def samples(self):
            time_ms = 0
            while True:
                yield make_sample(time_ms, speed_ms=40.0)
                time_ms += 10
                await asyncio.sleep(0.005)

    monkeypatch.setattr(calibrate_cli, "LiveTelemetry", Driving)

    code = main(["calibrate", "--timeout", "0.3", "--store", str(tmp_path / "cars.json")])

    assert code == EXIT_FAILED
    assert "timeout — car never reached rest" in capsys.readouterr().err


def test_calibrate_reports_a_port_that_is_taken(tmp_path, capsys):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as holder:
        if sys.platform == "win32":
            holder.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        holder.bind(("127.0.0.1", 0))
        taken = str(holder.getsockname()[1])

        free = str(_free_udp_port())
        store = str(tmp_path / "c.json")
        code = main(
            ["calibrate", "--store", store, "--outsim-port", taken, "--outgauge-port", free]
        )

    assert code == EXIT_FAILED
    assert f"UDP port {taken} (OutSim)" in capsys.readouterr().err


def test_calibrate_says_what_insim_refused(monkeypatch, tmp_path, capsys):
    """LFS with an admin password: the command ended in a traceback."""

    class Refused:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self):
            raise InSimHandshakeError("LFS closed the connection before its version reply")

        async def __aexit__(self, *exc) -> bool:
            return False

    monkeypatch.setattr(calibrate_cli, "LiveTelemetry", Refused)

    code = main(["calibrate", "--insim-host", "127.0.0.1", "--store", str(tmp_path / "c.json")])

    assert code == EXIT_FAILED
    err = capsys.readouterr().err
    assert "[calibrate] InSimHandshakeError: LFS closed the connection" in err
    assert "Traceback" not in err


def test_calibrate_refuses_flags_it_cannot_measure_with_before_asking_to_park(tmp_path, capsys):
    """``--outsim-opts 40`` has no time stamp: a traceback, after "Park the car"."""
    code = main(
        ["calibrate", "--outsim-opts", "40", "--store", str(tmp_path / "c.json"), *_ports()]
    )

    assert code == EXIT_USAGE
    err = capsys.readouterr().err
    assert "[calibrate] OutSim Opts 0x40 cannot be captured" in err
    assert "Park the car" not in err


def test_calibrate_says_when_it_would_forward_to_its_own_port(tmp_path, capsys):
    port = str(_free_udp_port())
    argv = ["calibrate", "--store", str(tmp_path / "c.json"), "--forward-outsim", port]
    argv += ["--outsim-port", port, "--outgauge-port", str(_free_udp_port())]

    assert main(argv) == EXIT_FAILED

    assert f"[calibrate] cannot forward OutSim to 127.0.0.1:{port}" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# Standard streams
# ---------------------------------------------------------------------------


class _ClosedPipe:
    """A standard stream whose other end is gone."""

    def __init__(self) -> None:
        self.attempts = 0

    def write(self, text: str) -> int:
        self.attempts += 1
        raise BrokenPipeError(32, "Broken pipe")

    def flush(self) -> None:
        raise BrokenPipeError(32, "Broken pipe")

    def isatty(self) -> bool:
        return False


def test_a_capture_whose_parent_closed_the_pipe_still_writes_its_files(tmp_path, monkeypatch):
    """Every print raised OSError: the capture ended before its files were closed.

    This is the command started with ``python -m lfs_telemetry``, not the
    packaged executable, which was the only one protected.
    """
    assert not getattr(sys, "frozen", False)
    drive = Drive(ctx=new_context())
    drive.run(100 + 1000 + 300)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out, err = _ClosedPipe(), _ClosedPipe()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    target = tmp_path / "stint.csv"

    code = main(
        ["capture", str(target), "--insim-host", "127.0.0.1", "--per-lap", "--status-events"]
    )

    assert code == EXIT_OK
    assert out.attempts > 5 and err.attempts > 5, "it did try to say what it was doing"
    assert len(data_rows(target)) == 280
    assert len(list(tmp_path.glob("*_lap01.csv"))) == 1
    assert sys.stdout is out and sys.stderr is err, "the streams are put back"


def test_the_streams_are_protected_while_a_command_runs_and_put_back_after(monkeypatch):
    pipe = _ClosedPipe()
    monkeypatch.setattr(sys, "stderr", pipe)

    with protected_std_streams():
        assert isinstance(sys.stderr, _ResilientTextStream)
        print("into the void", file=sys.stderr)
        sys.stderr.flush()
        with protected_std_streams():  # a command run from inside a command
            assert isinstance(sys.stderr, _ResilientTextStream)
            print("again", file=sys.stderr)

    assert sys.stderr is pipe and pipe.attempts >= 2


def test_a_protected_stream_passes_everything_else_through(capsys):
    with protected_std_streams():
        print("hello")
        assert sys.stdout.isatty() is False
        assert sys.stdout.encoding  # argparse and logging ask for it

    assert capsys.readouterr().out == "hello\n"
    assert _ResilientTextStream(None).write("x") == 1
    assert _ResilientTextStream(None).isatty() is False


def test_redirected_output_of_a_real_process_is_utf8(tmp_path):
    """Studio reads the pipe as UTF-8; the child used to write the ANSI code page."""
    code = (
        "import sys\n"
        "from lfs_telemetry.cli._common import protected_std_streams\n"
        "with protected_std_streams():\n"
        "    print('armed — recording… ñ', file=sys.stderr)\n"
        "    print('vuelta — 1')\n"
    )
    env = {k: v for k, v in __import__("os").environ.items() if not k.startswith("PYTHONIOENC")}
    env.pop("PYTHONUTF8", None)
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, env=env, timeout=60)

    assert proc.returncode == 0, proc.stderr
    assert proc.stderr.decode("utf-8").strip() == "armed — recording… ñ"
    assert proc.stdout.decode("utf-8").strip() == "vuelta — 1"


# ---------------------------------------------------------------------------
# --outsim-opts
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("text", ["1ff", "1FF", "0x1ff", "0X1FF", " 1ff "])
def test_outsim_opts_is_hexadecimal_as_in_cfg_txt(text):
    """``OutSim Opts 1ff`` is how LFS writes it; ``int(text, 0)`` refused that."""
    assert hex_flags(text) == 0x1FF


def test_outsim_opts_is_always_read_as_hexadecimal():
    assert hex_flags("0") == 0
    assert hex_flags("10") == 0x10


@pytest.mark.parametrize("text", ["zz", "", "0x", "-1", "1.5"])
def test_outsim_opts_that_is_not_hexadecimal_is_a_usage_error(text, tmp_path, capsys):
    with pytest.raises(SystemExit) as raised:
        main(["capture", str(tmp_path / "s.csv"), "--outsim-opts", text])

    assert raised.value.code == 2
    assert "--outsim-opts" in capsys.readouterr().err


def test_the_capture_command_takes_outsim_opts_as_written_in_cfg_txt(tmp_path, monkeypatch):
    live = FakeLive.install(monkeypatch, [], None)

    main(["capture", str(tmp_path / "s.csv"), "--outsim-opts", "1ff"])

    assert live.created[0].kwargs["outsim_opts"] == 0x1FF
    assert _common.OSO_ALL == 0x1FF
