"""The status channel between a capture and the program that runs it (ERR-47).

One line of JSON per event on the capture's standard output; the text on
standard error is for people. The Capture tab of Studio used to read the
state of the capture back out of that text.
"""

from __future__ import annotations

import ast
import io
import json
import sys
import time
from pathlib import Path

import pytest

from lfs_telemetry.app.capture_runner import (
    INSIM_CONNECTED,
    INSIM_LOST,
    INSIM_UNKNOWN,
    INSIM_WAITING,
    CaptureProgress,
    CaptureRunner,
)
from lfs_telemetry.capture import CaptureOptions, CaptureSession, StatusReporter
from lfs_telemetry.capture.status import EVENTS, FAILURES
from lfs_telemetry.capture.store import CaptureFiles
from lfs_telemetry.cli import main
from lfs_telemetry.cli.capture import _cmd_capture
from lfs_telemetry.telemetry.lap_files import (
    LapFileSet,
    StreamedCsv,
    remove_unfinished_laps,
)
from lfs_telemetry.telemetry.lap_slicer import lap_file_path
from lfs_telemetry.telemetry.session_naming import lap_index_of, without_lap_index
from tests._capture_sim import Drive, FakeLive, capture_args, new_context

SRC = Path(__file__).resolve().parents[1] / "src" / "lfs_telemetry"


def _events(text: str) -> list[dict]:
    return [json.loads(line) for line in text.splitlines()]


def _missing(paths: list[str]) -> list[str]:
    return [path for path in paths if not Path(path).exists()]


# ---------------------------------------------------------------------------
# The reporter
# ---------------------------------------------------------------------------


def test_each_event_is_one_line_of_json_on_the_event_stream():
    text, events = io.StringIO(), io.StringIO()
    now = [100.0]
    status = StatusReporter(text, events=events, clock=lambda: now[0])

    now[0] = 101.5
    status.say("armed: car moving (15.1 km/h)", "armed", speed_ms=4.2)
    now[0] = 190.25
    status.say("wrote 9500 rows to C:\\ws\\stint_lap01.csv", "lap_written", lap_index=1, rows=9500)
    status.debug("hb")

    assert text.getvalue().splitlines() == [
        "[capture] armed: car moving (15.1 km/h)",
        "[capture] wrote 9500 rows to C:\\ws\\stint_lap01.csv",
        "[debug] hb",
    ]
    assert _events(events.getvalue()) == [
        {
            "event": "armed",
            "level": "info",
            "seq": 1,
            "t": 1.5,
            "text": "armed: car moving (15.1 km/h)",
            "data": {"speed_ms": 4.2},
        },
        {
            "event": "lap_written",
            "level": "info",
            "seq": 2,
            "t": 90.25,
            "text": "wrote 9500 rows to C:\\ws\\stint_lap01.csv",
            "data": {"lap_index": 1, "rows": 9500},
        },
    ]


def test_an_event_line_is_ascii_whatever_it_says():
    """The pipe may be read in any encoding: nothing in the line depends on it."""
    events = io.StringIO()
    status = StatusReporter(io.StringIO(), events=events)

    status.say("wrote 10 rows to C:\\Users\\Íñigo\\vuelta — 1.csv", "lap_written", path="Íñigo")

    line = events.getvalue()
    assert line.isascii() and line.count("\n") == 1
    assert json.loads(line)["data"] == {"path": "Íñigo"}


def test_a_failure_is_marked_as_one():
    events = io.StringIO()
    status = StatusReporter(io.StringIO(), events=events)

    status.say("aborted: OSError: socket gone", "aborted", error="OSError")
    status.say("stopped by user", "stopped")

    assert [(e["event"], e["level"]) for e in _events(events.getvalue())] == [
        ("aborted", "error"),
        ("stopped", "info"),
    ]


def test_events_are_flushed_one_by_one():
    """A pipe is block-buffered: an event must not wait for the next 8 KiB."""

    class Pipe(io.StringIO):
        flushes = 0

        def flush(self) -> None:
            self.flushes += 1

    pipe = Pipe()
    status = StatusReporter(io.StringIO(), events=pipe)
    status.say("a", "message")
    status.say("b", "message")

    assert pipe.flushes == 2


def test_without_an_event_stream_nothing_but_the_text_is_written(capsys):
    StatusReporter().say("armed: car moving", "armed")

    captured = capsys.readouterr()
    assert captured.err == "[capture] armed: car moving\n"
    assert captured.out == ""


def test_every_event_the_capture_reports_is_in_the_vocabulary():
    """``EVENTS`` is what a reader goes by: nothing is reported under another name."""
    reported: set[str] = set()
    for path in [*SRC.glob("capture/*.py"), *SRC.glob("cli/*.py")]:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "say"
            ):
                continue
            if len(node.args) < 2:
                reported.add("message")
                continue
            name = node.args[1]
            assert isinstance(name, ast.Constant) and isinstance(name.value, str), (
                f"{path.name}:{node.lineno}: the name of an event is a literal"
            )
            reported.add(name.value)
    assert len(reported) > 20
    assert reported <= set(EVENTS), sorted(reported - set(EVENTS))
    assert set(EVENTS) - reported <= {"message"}, "the vocabulary lists what is reported"
    assert FAILURES.issubset(EVENTS)


# ---------------------------------------------------------------------------
# What a reader makes of the events
# ---------------------------------------------------------------------------


def _apply(progress: CaptureProgress, name: str, level: str = "info", text: str = "", **data):
    progress.apply({"event": name, "level": level, "text": text, "seq": 1, "t": 0.0, "data": data})


def test_progress_follows_the_connection_to_lfs():
    progress = CaptureProgress()
    assert progress.insim == INSIM_UNKNOWN
    for name, state in (
        ("starting", INSIM_UNKNOWN),
        ("insim_waiting", INSIM_WAITING),
        ("insim_connected", INSIM_CONNECTED),
        ("insim_ready", INSIM_CONNECTED),
        ("insim_lost", INSIM_LOST),
        ("insim_connected", INSIM_CONNECTED),
    ):
        _apply(progress, name)
        assert progress.insim == state, name


def test_progress_counts_lap_files_however_many_there_are():
    progress = CaptureProgress()
    _apply(progress, "lap_written", lap_index=0, path="a_lap00.csv", complete=False)
    for index in range(1, 151):
        _apply(progress, "progress", samples=200 * index)
        _apply(
            progress, "lap_written", lap_index=index, path=f"a_lap{index:02d}.csv", complete=True
        )

    assert (progress.laps, progress.partial_laps, progress.lap_files) == (150, 1, 151)
    assert progress.last_lap_file == "a_lap150.csv"
    assert progress.samples == 30_000


def test_progress_keeps_what_went_wrong():
    progress = CaptureProgress()
    _apply(progress, "armed")
    assert progress.armed and progress.error == ""

    _apply(progress, "aborted", "error", "aborted: OSError: socket gone")
    _apply(progress, "nothing_to_write", text="no samples buffered, nothing to write.")
    _apply(progress, "finished", exit_code=1, samples=0, laps=0)

    assert progress.error == "aborted: OSError: socket gone"
    assert progress.finished


def test_progress_ignores_what_it_does_not_know():
    progress = CaptureProgress()
    progress.apply({"event": "something_new", "data": "not a mapping"})
    progress.apply({"event": "progress", "data": {"samples": "many"}})

    assert progress.events == 2 and progress.samples == 0


# ---------------------------------------------------------------------------
# The capture command
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("failure", ["open", "flush", "close", "lap"])
async def test_csv_errors_reach_the_exit_code_and_the_final_event(
    tmp_path, monkeypatch, capsys, failure
):
    drive = Drive(ctx=new_context())
    drive.run(1200)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "session.csv"
    closed = []
    close = StreamedCsv.close

    def close_file(file, meta=None):
        close(file, meta)
        closed.append(file.path)
        if failure == "close" and file.path == out:
            raise OSError("failed to commit the header")

    def fail(*args):
        raise OSError("disk full")

    monkeypatch.setattr(StreamedCsv, "close", close_file)
    if failure == "open":
        out.mkdir()
    elif failure == "flush":
        monkeypatch.setattr(StreamedCsv, "flush", fail)
    elif failure == "lap":
        monkeypatch.setattr(LapFileSet, "seal", fail)

    args = capture_args(out, per_lap=True, status_events=True)
    code = await _cmd_capture(args)
    events = _events(capsys.readouterr().out)
    assert code == 1
    assert events[-1]["event"] == "finished" and events[-1]["data"]["exit_code"] == code
    names = [e["event"] for e in events]
    if failure == "lap":
        assert "lap_write_failed" in names and "session_written" in names
    else:
        assert names.count("write_failed") == 1 and "session_written" not in names
    if failure != "open":
        assert out in closed


async def test_the_command_reports_its_events_on_stdout_when_asked(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=new_context())
    drive.run(100 + 2 * 1000 + 100)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    args = capture_args(
        tmp_path / "stint.csv", per_lap=True, include_out_lap=True, status_events=True
    )

    assert await _cmd_capture(args) == 0

    captured = capsys.readouterr()
    events = _events(captured.out)
    names = [event["event"] for event in events]
    assert [event["seq"] for event in events] == list(range(1, len(events) + 1))
    assert names[0] in ("no_stop_condition", "starting")
    for expected in ("insim_waiting", "insim_ready", "armed", "tracking", "session_written"):
        assert expected in names, expected
    assert names[-1] == "finished"
    assert events[-1]["data"] == {"exit_code": 0, "samples": 440, "laps": 2}
    written = [event["data"] for event in events if event["event"] == "lap_written"]
    assert [(lap["lap_index"], lap["complete"]) for lap in written] == [
        (0, False),
        (1, True),
        (2, True),
        (3, False),
    ]
    assert _missing([lap["path"] for lap in written]) == []
    # The text for people is still all there, on the other stream.
    assert "[capture] armed: car moving" in captured.err
    assert all(f"[capture] {event['text']}\n" in captured.err for event in events)


async def test_the_command_says_when_insim_connects_and_when_it_drops(
    tmp_path, monkeypatch, capsys
):
    import asyncio

    ctx = new_context()
    ctx.connected = False  # still waiting for LFS
    FakeLive.install(monkeypatch, [], ctx, hang=True)
    stop_file = tmp_path / ".stop"
    task = asyncio.ensure_future(
        _cmd_capture(capture_args(tmp_path / "s.csv", stop_file=stop_file, status_events=True))
    )
    names: list[str] = []

    async def reported(count: int) -> None:
        """Wait until the capture has reported ``count`` changes of the connection."""
        for _ in range(500):
            names.extend(event["event"] for event in _events(capsys.readouterr().out))
            if sum(name in ("insim_connected", "insim_lost") for name in names) >= count:
                return
            await asyncio.sleep(0.02)
        raise AssertionError(f"only saw {names}")

    await asyncio.sleep(0.25)  # nothing to report while it waits
    ctx.connected = True  # LFS answered
    await reported(1)
    ctx.mark_disconnected()  # LFS was closed
    await reported(2)
    ctx.connected = True  # and started again
    await reported(3)
    stop_file.write_text("stop", encoding="utf-8")
    await asyncio.wait_for(task, 10)

    names.extend(event["event"] for event in _events(capsys.readouterr().out))
    insim = [name for name in names if name.startswith("insim_") and name != "insim_ready"]
    assert insim == ["insim_waiting", "insim_connected", "insim_lost", "insim_connected"]


async def test_overlay_only_mode_writes_less_than_one_line_a_second(tmp_path, monkeypatch, capsys):
    """It printed "0 samples" for every sample: a hundred lines a second."""
    drive = Drive(ctx=new_context(), dt_ms=10, step_m=0.5)
    drive.run(100 + 150)  # 500 samples at 100 Hz: five seconds of driving
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    args = capture_args(
        tmp_path / "stint.csv", no_csv=True, live_file=tmp_path / "live.json", status_events=True
    )

    assert await _cmd_capture(args) == 0

    captured = capsys.readouterr()
    seconds = len(drive.samples) / 100.0
    progress = [line for line in captured.err.splitlines() if line.endswith(" samples")]
    assert progress == ["[capture] 200 samples", "[capture] 400 samples"]
    assert len(progress) < seconds
    assert sum(e["event"] == "progress" for e in _events(captured.out)) < seconds


def test_status_events_is_an_option_of_the_command(capsys):
    with pytest.raises(SystemExit) as raised:
        main(["capture", "--help"])

    assert raised.value.code == 0
    assert "--status-events" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# The runner
# ---------------------------------------------------------------------------

# A stand-in capture: events on stdout, a lot of text on stderr.
TALKATIVE_CHILD = r"""
import json, sys, time
def event(name, text="", level="info", **data):
    print(json.dumps({"event": name, "level": level, "text": text, "data": data}), flush=True)
event("insim_waiting", host="127.0.0.1", port=29999)
event("insim_connected")
event("armed", speed_ms=5.0)
for lap in range(1, 21):
    for n in range(60):
        print(f"[capture] {n} samples", file=sys.stderr)
    event("lap_written", lap_index=lap, path=f"stint_lap{lap:02d}.csv", rows=9000, complete=True)
print("not an event", flush=True)
print('{"no": "event name"}', flush=True)
event("aborted", "aborted: OSError: socket gone", level="error")
event("finished", exit_code=3, samples=1234, laps=20)
sys.stderr.flush()
sys.exit(3)
"""


def _until(condition, timeout_s: float, what: str) -> None:
    deadline = time.monotonic() + timeout_s
    while not condition():
        if time.monotonic() > deadline:
            raise AssertionError(f"timed out waiting for {what}")
        time.sleep(0.02)


def test_the_runner_reads_the_state_from_events_not_from_the_log(tmp_path):
    """1200 lines of text went through a log of 400: the state is all there."""
    runner = CaptureRunner(launcher=[sys.executable, "-c", TALKATIVE_CHILD])
    runner.start(workspace=tmp_path)
    _until(lambda: runner.status()["exit_code"] is not None, 60, "the child to end")

    st = runner.status()
    assert st["exit_code"] == 3 and not st["running"]
    assert st["insim"] == INSIM_CONNECTED and st["armed"] is True
    assert (st["laps"], st["partial_laps"], st["lap_files"]) == (20, 0, 20)
    assert st["last_lap_file"] == "stint_lap20.csv"
    assert st["error"] == "aborted: OSError: socket gone"
    assert st["finished"] is True and st["samples"] == 1234
    assert st["events"] == 25
    # The two pipes are drained independently. The 400-line tail may have
    # dropped either or both of the plain stdout lines by the time we read it.
    assert len(st["log"]) == 400 and st["log_total"] == 1200 + 2 + 1
    assert st["log"][-1] == "[runner] process exited (code=3)"
    assert not any("lap_written" in line for line in st["log"])
    stderr = [line for line in st["log"] if line.startswith("[capture]")]
    assert 397 <= len(stderr) <= 399
    assert stderr == [f"[capture] {i % 60} samples" for i in range(1200 - len(stderr), 1200)]


def test_runner_keeps_plain_stdout_among_the_capture_log_lines(tmp_path):
    """Keep the entire log to verify both streams regardless of reader scheduling."""
    runner = CaptureRunner(launcher=[sys.executable, "-c", TALKATIVE_CHILD], log_lines=1203)
    runner.start(workspace=tmp_path)
    _until(lambda: runner.status()["exit_code"] is not None, 60, "the child to end")

    log = runner.status()["log"]
    assert len(log) == 1203
    assert [line for line in log if not line.startswith("[capture]")] == [
        "not an event",
        '{"no": "event name"}',
        "[runner] process exited (code=3)",
    ]


def test_the_runner_asks_the_capture_for_its_events(tmp_path):
    echo = "import sys\nprint(' '.join(sys.argv[1:]), file=sys.stderr)\n"
    runner = CaptureRunner(launcher=[sys.executable, "-c", echo])

    runner.start(workspace=tmp_path)
    _until(lambda: runner.status()["exit_code"] is not None, 60, "the child to end")
    recording = runner.status()["log"][0].split()
    runner.start(workspace=tmp_path, write_csv=False)
    _until(lambda: runner.status()["exit_code"] is not None, 60, "the child to end")
    overlay = runner.status()["log"][0].split()

    assert recording[0] == overlay[0] == "capture"
    assert {"--status-events", "--per-lap", "--include-out-lap"} <= set(recording)
    assert "--no-csv" not in recording
    # Nothing is written, so nothing about lap files is asked for; the
    # capture still waits for LFS and for the car.
    assert {"--status-events", "--no-csv", "--wait-on-track"} <= set(overlay)
    assert not {"--per-lap", "--include-out-lap", "--warmup-laps"} & set(overlay)


def test_a_launch_that_fails_leaves_nothing_running(tmp_path):
    runner = CaptureRunner(launcher=[str(tmp_path / "no-such-program")])

    with pytest.raises(OSError):
        runner.start(workspace=tmp_path)

    st = runner.status()
    assert st["running"] is False and st["exit_code"] is None
    assert runner.stop() == "Not running"


# ---------------------------------------------------------------------------
# Lap file names, and what a killed capture leaves behind
# ---------------------------------------------------------------------------


def test_lap_numbers_have_two_digits_up_to_99_and_more_after(tmp_path):
    names = [lap_file_path(tmp_path, "stint", "T", index, ".csv").name for index in (0, 7, 99, 100)]

    assert names == [
        "stint_T_lap00.csv",
        "stint_T_lap07.csv",
        "stint_T_lap99.csv",
        "stint_T_lap100.csv",
    ]
    assert [lap_index_of(name) for name in names] == [0, 7, 99, 100]


@pytest.mark.parametrize(
    ("name", "index"),
    [
        ("stint_20260705-105953_XFG_BL1_lap01.csv", 1),
        ("stint_20260705-105953_XFG_BL1_lap123.csv", 123),
        ("stint_20260705-105953_lap1234.csv.part", 1234),
        ("C:/ws/stint_1/stint_1_lap05.csv", 5),
        ("a/b/raf_Tester_BL1_FBM_LAP117.CSV", 117),  # renamed by hand or by another tool
        ("stint_lap5.csv", 5),
        ("stint_lap05", 5),
        ("stint_20260705-105953.csv", None),  # the session file
        ("lap_times.csv", None),
        ("overlap07.csv", None),
        ("stint_lap07_notes.csv", None),
        (None, None),
    ],
)
def test_the_lap_number_is_read_back_from_a_name(name, index):
    assert lap_index_of(name) == index


def test_the_laps_of_a_capture_share_the_rest_of_their_name():
    names = ["stint_XFG_BL1_lap01.csv", "stint_XFG_BL1_LAP117.csv", "stint_XFG_BL1.csv"]
    assert {without_lap_index(name) for name in names} == {"stint_XFG_BL1.csv"}
    assert without_lap_index("stint_lap07_notes") == "stint_lap07_notes"


def test_unfinished_lap_files_of_a_killed_capture_are_removed_at_the_next_start(tmp_path):
    killed = [
        tmp_path / "stint_20260705-105953_lap03.csv.part",
        tmp_path / "stint_20260705-105953_lap104.csv.part",
        tmp_path / "stint_lap02.csv.part",  # of a reslice
    ]
    kept = [
        tmp_path / "stint_20260705-105953_XFG_BL1_lap01.csv",  # a finished lap
        tmp_path / "stint.csv",
        tmp_path / "other_20260705-105953_lap03.csv.part",  # another capture's
        tmp_path / "stint_long_20260705-105953_lap03.csv.part",
        tmp_path / "live.json.x1.tmp",
    ]
    for path in [*killed, *kept]:
        path.write_text("x", encoding="utf-8")
    out = io.StringIO()

    CaptureFiles(tmp_path / "stint.csv", StatusReporter(out), per_lap=True)

    assert [path.exists() for path in killed] == [False, False, False]
    assert all(path.exists() for path in kept)
    assert "removed 3 unfinished lap file(s) left by an earlier capture" in out.getvalue()


def test_nothing_is_removed_when_no_lap_files_are_written(tmp_path):
    part = tmp_path / "stint_20260705-105953_lap03.csv.part"
    part.write_text("x", encoding="utf-8")

    CaptureFiles(tmp_path / "stint.csv", StatusReporter(io.StringIO()), per_lap=False)

    assert part.exists()
    assert remove_unfinished_laps(tmp_path / "missing", "stint") == 0


def test_a_capture_does_not_remove_its_own_lap_in_progress(tmp_path):
    session = CaptureSession(
        CaptureOptions(output=tmp_path / "stint.csv", per_lap=True, include_out_lap=True),
        status=StatusReporter(io.StringIO()),
    )
    session.armed = True
    drive = Drive(ctx=new_context())
    drive.run(100 + 1000 + 300)
    for sample in drive.arrivals():
        session.handle_sample(sample)
    session.files.sync()

    assert len(list(tmp_path.glob("*.part"))) == 1  # the lap in progress
    session.finish()
    assert list(tmp_path.glob("*.part")) == []
    assert len(list(tmp_path.glob("*_lap*.csv"))) == 3
