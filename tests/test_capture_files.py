"""The files of a capture are written while it runs (ERR-44, OPT-13).

Every sample used to stay in a list until the capture stopped (1.1 GB per
hour), the session file was written only then, and each lap file was
written inside the receive loop, which stopped receiving for the 0.7 s a
lap of 10 000 rows takes.
"""

from __future__ import annotations

import asyncio
import gc
import io
import logging
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from lfs_telemetry.capture import CaptureOptions, CaptureSession, StatusReporter
from lfs_telemetry.capture.store import CaptureFiles
from lfs_telemetry.cli import _state
from lfs_telemetry.cli import capture as capture_module
from lfs_telemetry.cli.capture import _cmd_capture
from lfs_telemetry.telemetry.catalog import inspect_capture
from lfs_telemetry.telemetry.csv_meta import read_preamble
from lfs_telemetry.telemetry.lap_files import StreamedCsv, recover_unfinished_laps
from lfs_telemetry.telemetry.lap_slicer import LapObservation, LapTracker, reslice_csv
from lfs_telemetry.telemetry.live import LiveTelemetry, TelemetrySample
from lfs_telemetry.telemetry.replay import read_csv_dataframe
from tests._capture_sim import Drive, FakeLive, capture_args, data_rows, make_sample
from tests._wire import cstruct
from tests.test_live_udp import OS_MAIN, outgauge_pack

REPO = Path(__file__).resolve().parents[1]


def _lap_files(folder: Path) -> dict[str, int]:
    return {
        path.stem.rsplit("_", 1)[-1]: len(data_rows(path))
        for path in sorted(folder.glob("*_lap*.csv"))
    }


def _session(tmp_path: Path, **options) -> tuple[CaptureSession, io.StringIO]:
    out = io.StringIO()
    options.setdefault("per_lap", True)
    options.setdefault("include_out_lap", True)
    session = CaptureSession(
        CaptureOptions(output=tmp_path / "stint.csv", **options), status=StatusReporter(out)
    )
    session.armed = True  # no waiting for the car in these tests
    return session, out


def _feed(session: CaptureSession, drive: Drive) -> None:
    for sample in drive.arrivals():
        session.handle_sample(sample)


# ---------------------------------------------------------------------------
# Memory
# ---------------------------------------------------------------------------


def test_the_samples_of_a_capture_are_not_kept(tmp_path):
    session, _ = _session(tmp_path)
    position = 900.0
    for i in range(6000):  # thirty laps of the 1000 m track
        session.handle_sample(make_sample(60_000 + i * 100, ruler_m=position))
        position = (position + 5.0) % 1000.0
    assert session.files is not None
    session.files.sync()
    gc.collect()

    alive = sum(1 for obj in gc.get_objects() if isinstance(obj, TelemetrySample))

    assert alive < 20
    assert session.files.rows == 6000
    session.finish()
    assert len(data_rows(tmp_path / "stint.csv")) == 6000


# ---------------------------------------------------------------------------
# On disk while the capture runs
# ---------------------------------------------------------------------------


def test_the_session_file_and_the_closed_laps_are_on_disk_during_the_capture(tmp_path):
    session, _ = _session(tmp_path)
    drive = Drive(ctx=None)
    drive.run(100 + 2000 + 300)
    _feed(session, drive)
    assert session.files is not None

    session.files.sync()

    assert len(data_rows(tmp_path / "stint.csv")) == 480
    assert _lap_files(tmp_path) == {"lap00": 20, "lap01": 200, "lap02": 200}
    (in_progress,) = tmp_path.glob("*.part")
    assert in_progress.name.endswith("_lap03.csv.part")
    assert len(data_rows(in_progress)) == 60

    session.finish()
    assert _lap_files(tmp_path)["lap03"] == 60 and not list(tmp_path.glob("*.part"))


def test_what_is_written_reaches_the_disk_within_the_flush_interval(tmp_path):
    files = CaptureFiles(tmp_path / "s.csv", StatusReporter(io.StringIO()), flush_interval_s=0.05)
    for i in range(30):
        files.add(make_sample(i * 100), 0)

    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        if (tmp_path / "s.csv").exists() and len(data_rows(tmp_path / "s.csv")) == 30:
            break
        time.sleep(0.01)

    assert len(data_rows(tmp_path / "s.csv")) == 30  # nobody asked for a flush
    files.close()


def test_a_busy_capture_is_flushed_too(tmp_path):
    """Samples that keep coming must not put the flush off for ever."""
    files = CaptureFiles(tmp_path / "s.csv", StatusReporter(io.StringIO()), flush_interval_s=0.05)
    seen = 0
    for i in range(400):
        files.add(make_sample(i * 10), 0)
        time.sleep(0.001)
        if i == 300 and (tmp_path / "s.csv").exists():
            seen = len(data_rows(tmp_path / "s.csv"))
    files.close()

    assert seen >= 100
    assert len(data_rows(tmp_path / "s.csv")) == 400


def test_a_killed_capture_leaves_its_files_readable(tmp_path):
    """Kill the process in the middle of a lap: nothing closed is lost."""
    script = f"""
import sys, time
from pathlib import Path
from lfs_telemetry.capture import CaptureOptions, CaptureSession
from tests._capture_sim import Drive

session = CaptureSession(CaptureOptions(
    output=Path({str(tmp_path / "stint.csv")!r}), per_lap=True, include_out_lap=True))
drive = Drive(ctx=None)
drive.run(100 + 2000 + 300)
for sample in drive.arrivals():
    session.handle_sample(sample)
time.sleep(1.6)   # more than the flush interval
late = Drive(ctx=None, start_m=300.0, t0_ms=drive.time_ms)
late.run(25)
for sample in late.arrivals():
    session.handle_sample(sample)
print("READY", flush=True)
time.sleep(60)
"""
    proc = subprocess.Popen(
        [sys.executable, "-c", script], cwd=REPO, stdout=subprocess.PIPE, text=True
    )
    try:
        assert proc.stdout is not None
        assert proc.stdout.readline().strip() == "READY"
    finally:
        proc.kill()
        proc.wait(10)

    session_file = tmp_path / "stint.csv"
    rows = len(data_rows(session_file))
    # At most the last second is missing: the 5 samples sent just before the kill.
    assert 480 <= rows <= 485
    assert _lap_files(tmp_path) == {"lap00": 20, "lap01": 200, "lap02": 200}
    frame = read_csv_dataframe(session_file)
    assert len(frame) == rows and frame["time_ms"].is_monotonic_increasing
    # The lap that was being driven can be recovered from the session file.
    recovered = reslice_csv(session_file, out_dir=tmp_path / "again", include_out_lap=True)
    assert [(lap.lap_index, n) for _, lap, n in recovered][:3] == [(0, 20), (1, 200), (2, 200)]
    assert recovered[3][2] >= 60


def test_a_killed_capture_without_a_session_file_keeps_the_lap_it_was_writing(tmp_path):
    """Studio records laps only: the lap in progress comes back from its temporary file."""
    script = f"""
import sys, time
from pathlib import Path
from lfs_telemetry.capture import CaptureOptions, CaptureSession
from tests._capture_sim import Drive

session = CaptureSession(CaptureOptions(
    output=Path({str(tmp_path / "stint.csv")!r}), per_lap=True, include_out_lap=True,
    no_aggregate=True))
drive = Drive(ctx=None)
drive.run(100 + 2000 + 300)
for sample in drive.arrivals():
    session.handle_sample(sample)
time.sleep(1.6)   # more than the flush interval
late = Drive(ctx=None, start_m=300.0, t0_ms=drive.time_ms)
late.run(25)
for sample in late.arrivals():
    session.handle_sample(sample)
print("READY", flush=True)
time.sleep(60)
"""
    proc = subprocess.Popen(
        [sys.executable, "-c", script], cwd=REPO, stdout=subprocess.PIPE, text=True
    )
    try:
        assert proc.stdout is not None
        assert proc.stdout.readline().strip() == "READY"
    finally:
        proc.kill()
        proc.wait(10)

    assert not (tmp_path / "stint.csv").exists()
    assert _lap_files(tmp_path) == {"lap00": 20, "lap01": 200, "lap02": 200}
    (part,) = tmp_path.glob("*.part")
    # Nothing lists a temporary file: without this the lap being driven would be lost.
    (lap,) = recover_unfinished_laps(tmp_path)
    assert lap.name == part.name.removesuffix(".part") and not part.exists()
    rows = data_rows(lap)
    # At most the last second is missing: the 5 samples sent just before the kill.
    assert 60 <= len(rows) <= 65
    meta = read_preamble(lap).meta
    assert meta["kind"] == "lap" and meta["lap_index"] == 3 and meta["complete"] is False
    assert meta["samples"] == len(rows) and meta["duration_s"] > 0
    frame = read_csv_dataframe(lap)
    assert len(frame) == len(rows) and frame["time_ms"].is_monotonic_increasing
    # The list shows it as a piece of a lap, which no average counts.
    info = inspect_capture(lap)
    assert info is not None and info.kind == "lap" and not info.complete
    assert info.lap_index == 3 and info.samples == len(rows) and not info.counts_as_lap
    # The whole run is on disk once: the laps hold every row a session file would.
    assert sum(_lap_files(tmp_path).values()) == 420 + len(rows)
    assert recover_unfinished_laps(tmp_path) == []


def test_recovery_keeps_whole_rows_and_never_replaces_a_lap(tmp_path):
    schema, header = "# lfs-telemetry telemetry schema=3\n", "time_ms,speed\n"

    def unfinished(name: str, *rows: str, torn: str = "") -> Path:
        file = StreamedCsv(tmp_path / name, schema, header, {"kind": "lap", "lap_index": 4})
        for row in rows:
            file.write(row)
        file._fp.write(torn)  # the process died in the middle of a row
        file._fp.close()
        return file.path

    torn = unfinished("stint_lap04.csv.part", "1000,10\n", "1010,11\n", torn="1020,")
    empty = unfinished("stint_lap05.csv.part", torn="2000,")
    taken = unfinished("stint_lap06.csv.part", "3000,30\n")
    (tmp_path / "stint_lap06.csv").write_text("already here", encoding="utf-8")
    other = tmp_path / "notes.csv.part"
    other.write_text("not a lap", encoding="utf-8")

    assert recover_unfinished_laps(tmp_path) == [tmp_path / "stint_lap04.csv"]
    lap = tmp_path / "stint_lap04.csv"
    assert data_rows(lap) == ["1000,10", "1010,11"]
    meta = read_preamble(lap).meta
    assert (meta["samples"], meta["complete"], meta["duration_s"]) == (2, False, 0.01)
    assert meta["lap_index"] == 4 and "created_utc" in meta
    # The line of facts keeps its reserved width, so the rows did not move.
    assert lap.read_text(encoding="utf-8").startswith(schema + "# meta ")
    assert not torn.exists() and not empty.exists()
    assert not (tmp_path / "stint_lap05.csv").exists()
    # A lap already on disk wins, and its temporary twin stays for a person to look at.
    assert (tmp_path / "stint_lap06.csv").read_text(encoding="utf-8") == "already here"
    assert taken.exists() and other.read_text(encoding="utf-8") == "not a lap"
    assert recover_unfinished_laps(tmp_path / "missing") == []


def _cut_short(folder: Path, name: str = "stint_lap04.csv.part") -> Path:
    """What a killed capture leaves of the lap it was writing: two whole rows."""
    file = StreamedCsv(
        folder / name,
        "# lfs-telemetry telemetry schema=3\n",
        "time_ms,speed\n",
        {"kind": "lap", "lap_index": 4},
    )
    file.write("1000,10\n")
    file.write("1010,11\n")
    file._fp.close()
    return file.path


def test_a_lap_cut_short_is_still_there_after_a_recovery_that_could_not_finish(
    tmp_path, monkeypatch
):
    """A sync client or a scanner can hold the new file for a moment. Nothing else has the lap."""
    from lfs_telemetry.telemetry import lap_files

    part = _cut_short(tmp_path)
    lap = tmp_path / "stint_lap04.csv"
    real, refused = lap_files.os.replace, []

    def held_once(source, target):
        if Path(target) == lap and not refused:
            refused.append(target)
            raise PermissionError(13, "held by another program")
        return real(source, target)

    monkeypatch.setattr(lap_files.os, "replace", held_once)
    assert recover_unfinished_laps(tmp_path) == []
    assert refused and [p.name for p in tmp_path.iterdir()] == [part.name]
    assert recover_unfinished_laps(tmp_path) == [lap]
    assert data_rows(lap) == ["1000,10", "1010,11"]
    assert [p.name for p in tmp_path.iterdir()] == [lap.name]


def test_the_copy_a_finished_recovery_could_not_remove_goes_with_the_next_one(
    tmp_path, monkeypatch
):
    part = _cut_short(tmp_path)
    real = Path.unlink

    def held(path, *args, **kwargs):
        if path == part:
            raise PermissionError(13, "held by another program")
        return real(path, *args, **kwargs)

    with monkeypatch.context() as patched:
        patched.setattr(Path, "unlink", held)
        (lap,) = recover_unfinished_laps(tmp_path)
    assert part.exists() and data_rows(lap) == ["1000,10", "1010,11"]
    made = lap.read_bytes()
    # The lap is made: what is left is a copy of it, not another lap to look at.
    assert recover_unfinished_laps(tmp_path) == []
    assert not part.exists() and lap.read_bytes() == made


def test_a_temporary_file_stays_beside_another_lap_that_has_its_name(tmp_path):
    """Only a copy of the lap on disk goes. Anything else may be all there is of a lap."""
    part = _cut_short(tmp_path)
    lap = tmp_path / "stint_lap04.csv"
    other = (
        "# lfs-telemetry telemetry schema=3\n"
        '# meta {"kind":"lap","lap_index":4}\n'
        "time_ms,speed\n"
        "9000,90\n"
        "9010,91\n"
    )
    lap.write_text(other, encoding="utf-8", newline="")
    assert recover_unfinished_laps(tmp_path) == []
    assert part.exists() and lap.read_text(encoding="utf-8") == other


def test_the_next_capture_of_studio_keeps_the_lap_a_power_cut_left_behind(tmp_path):
    """Nobody was there to recover it: neither the capture nor Studio."""
    drive = Drive(ctx=None)
    drive.run(100 + 1000 + 300)
    cut, _ = _session(tmp_path, no_aggregate=True, lap_folders=True)
    _feed(cut, drive)
    assert cut.files is not None and cut.files._laps is not None
    cut.files.sync()
    cut.files._laps.close(keep_parts=True)
    assert len(list(tmp_path.glob("*.part"))) == 1

    _, out = _session(tmp_path, no_aggregate=True, lap_folders=True)
    assert "kept 1 unfinished lap(s) of an earlier capture" in out.getvalue()
    (stint,) = {lap.parent for lap in tmp_path.rglob("*.csv")}
    assert _lap_files(stint) == {"lap00": 20, "lap01": 200, "lap02": 60}
    assert not list(tmp_path.glob("*.part"))


# ---------------------------------------------------------------------------
# The receive loop does not wait for the disk
# ---------------------------------------------------------------------------


async def test_closing_a_lap_does_not_hold_the_loop(tmp_path, monkeypatch, caplog):
    """asyncio's debug mode reports any step of the loop longer than 0.1 s."""
    loop = asyncio.get_running_loop()
    loop.set_debug(True)
    loop.slow_callback_duration = 0.1
    drive = Drive(ctx=None, step_m=0.2, dt_ms=10)  # 5000 samples per lap
    drive.run(100 + 1000 + 100)
    FakeLive.install(monkeypatch, drive.steps, None)
    out = tmp_path / "stint.csv"

    with caplog.at_level(logging.WARNING, logger="asyncio"):
        args = capture_args(out, per_lap=True, include_out_lap=True, insim_host=None)
        assert await _cmd_capture(args) == 0
    loop.set_debug(False)

    slow = [r.getMessage() for r in caplog.records if "took" in r.getMessage()]
    assert slow == []
    assert _lap_files(tmp_path) == {"lap00": 500, "lap01": 5000, "lap02": 500}


def test_the_capture_loop_only_hands_the_samples_over(tmp_path):
    """Adding a sample costs microseconds, whatever the disk is doing."""
    blocked = threading.Event()
    release = threading.Event()
    files = CaptureFiles(tmp_path / "s.csv", StatusReporter(io.StringIO()))
    original = files._write_row

    def slow_disk(sample, lap_index):
        blocked.set()
        release.wait(10)
        original(sample, lap_index)

    files._write_row = slow_disk  # type: ignore[method-assign]
    files.add(make_sample(0), 0)
    assert blocked.wait(5)

    started = time.perf_counter()
    for i in range(1, 2000):
        files.add(make_sample(i * 10), 0)
    took = time.perf_counter() - started
    release.set()
    files.close()

    assert took < 1.0  # 2000 samples while the writer was stuck
    assert len(data_rows(tmp_path / "s.csv")) == 2000


# ---------------------------------------------------------------------------
# CaptureFiles
# ---------------------------------------------------------------------------


def _track(files: CaptureFiles, drive: Drive) -> LapTracker:
    tracker = LapTracker()

    def seal() -> None:
        for event in tracker.drain():
            if event.kind == "sealed":
                files.seal(event.lap)

    for sample in drive.arrivals():
        files.add(sample, tracker.feed(LapObservation.from_sample(sample)).index)
        seal()
    tracker.finish()
    seal()
    return tracker


def test_only_complete_laps_get_a_file_unless_asked(tmp_path):
    out = io.StringIO()
    files = CaptureFiles(tmp_path / "s.csv", StatusReporter(out), per_lap=True)
    drive = Drive(ctx=None)
    drive.run(100 + 1000 + 300)

    _track(files, drive)
    files.close()

    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "s.csv",
        files._laps.written[0][0].name,
    ]
    assert files._laps.written[0][0].name.endswith("_XFG_unknown_lap01.csv")
    assert "wrote 200 rows to" in out.getvalue() and "(streaming)" in out.getvalue()
    assert f"wrote 280 rows to {tmp_path / 's.csv'}" in out.getvalue()


def test_the_session_tag_is_safe_in_a_file_name():
    from datetime import datetime

    from lfs_telemetry.telemetry.session_naming import session_tag

    when = datetime(2026, 7, 5, 10, 59, 53)
    assert session_tag("XFG", "BL1", now=when) == "20260705-105953_XFG_BL1"
    assert session_tag("A/B:C", None, timestamp="T") == "T_A_B_C_unknown"


def test_lap_files_without_a_session_file(tmp_path):
    files = CaptureFiles(
        tmp_path / "s.csv", StatusReporter(io.StringIO()), session_file=False, per_lap=True
    )
    drive = Drive(ctx=None)
    drive.run(100 + 1000 + 300)

    _track(files, drive)
    files.close()

    assert not (tmp_path / "s.csv").exists()
    assert _lap_files(tmp_path) == {"lap01": 200}


def test_a_capture_without_samples_says_so(tmp_path):
    out = io.StringIO()
    files = CaptureFiles(tmp_path / "s.csv", StatusReporter(out), per_lap=True)

    files.sync()
    files.close()
    files.close()  # closing twice is harmless

    assert list(tmp_path.iterdir()) == []
    assert out.getvalue() == "[capture] no samples buffered, nothing to write.\n"


def test_a_disk_error_is_reported_and_does_not_stop_the_capture(tmp_path):
    blocker = tmp_path / "not_a_folder"
    blocker.write_text("x", encoding="utf-8")
    out = io.StringIO()
    files = CaptureFiles(blocker / "s.csv", StatusReporter(out), per_lap=True)

    for i in range(50):
        files.add(make_sample(i * 100), 0)
    files.sync()
    files.close()

    assert isinstance(files.error, OSError)
    assert out.getvalue().count("[capture] flush failed:") == 1


def test_disk_failure_mid_lap_keeps_the_partial_out_of_completed_laps(tmp_path, monkeypatch):
    write = StreamedCsv.write

    def fail_mid_lap(file, line):
        if file.path.name.endswith("_lap02.csv.part") and file.rows == 100:
            raise OSError("disk full")
        write(file, line)

    monkeypatch.setattr(StreamedCsv, "write", fail_mid_lap)
    files = CaptureFiles(tmp_path / "s.csv", StatusReporter(io.StringIO()), per_lap=True)
    drive = Drive(ctx=None)
    drive.run(2400)
    _track(files, drive)
    files.close()

    assert files.status.failed
    assert _lap_files(tmp_path) == {"lap01": 200}
    (part,) = tmp_path.glob("*_lap02.csv.part")
    assert len(data_rows(part)) == 100


def test_tracker_failure_still_closes_the_writer(tmp_path, monkeypatch):
    session, _ = _session(tmp_path)
    session.handle_sample(make_sample(100))
    assert session.files is not None
    session.files.sync()

    def fail(self):
        raise RuntimeError("tracker failed")

    monkeypatch.setattr(LapTracker, "finish", fail)
    try:
        session.finish()
        assert session.status.failed
        assert session.files._thread is not None and not session.files._thread.is_alive()
        assert len(data_rows(tmp_path / "stint.csv")) == 1
    finally:
        session.files.close()


def test_a_sample_that_cannot_be_written_is_left_out_and_reported(tmp_path):
    out = io.StringIO()
    files = CaptureFiles(tmp_path / "s.csv", StatusReporter(out))
    broken = make_sample(100)
    broken.outgauge.rpm = None  # type: ignore[assignment]

    files.add(make_sample(0), 0)
    files.add(broken, 0)
    files.add(make_sample(200), 0)
    files.close()

    assert files.error is None and files.unwritable == 1
    assert len(data_rows(tmp_path / "s.csv")) == 2
    assert "WARNING: 1 sample(s) could not be written" in out.getvalue()


def test_an_incomplete_sample_is_not_recorded(tmp_path):
    files = CaptureFiles(tmp_path / "s.csv", StatusReporter(io.StringIO()))
    half = make_sample(0)
    half.outgauge = None

    files.add(half, 0)
    files.add(make_sample(100), 0)
    files.close()

    assert files.rows == 1 and len(data_rows(tmp_path / "s.csv")) == 1


# ---------------------------------------------------------------------------
# Over real sockets
# ---------------------------------------------------------------------------


def _outsim2(time_ms: int, ruler_m: float) -> bytes:
    """``struct OutSimPack2`` with OutSim Opts 1ff, at ``ruler_m`` on the track."""
    wheel = cstruct(
        ("float[7]", "SuspDeflect .. LeanRelToRoad", (0.0, 0.0, 0.0, 0.0, 1000.0, 0.0, 0.0)),
        ("byte[4]", "AirTemp SlipFraction Touching Sp3", (60, 0, 1, 0)),
        ("float[2]", "SlipRatio TanSlipAngle", (0.0, 0.0)),
    )
    return cstruct(
        ("char[4]", "L F S T", b"LFST"),
        ("int", "ID", 1),
        ("unsigned", "Time", time_ms),
        *OS_MAIN,
        ("float[5]", "OSInputs", (0.5, 0.0, 0.0, 0.0, 0.0)),
        ("byte[4]", "Gear Sp1 Sp2 Sp3", (3, 0, 0, 0)),
        ("float[2]", "EngineAngVel MaxTorqueAtVel", (500.0, 150.0)),
        ("float[2]", "CurrentLapDist IndexedDistance", (0.0, ruler_m)),
        ("OutSimWheel[4]", "OSWheels", [wheel] * 4),
        ("float[2]", "SteerTorque Spare", (0.0, 0.0)),
    )


async def test_no_sample_is_lost_when_laps_close(tmp_path, monkeypatch):
    """A real listener on loopback UDP: 1700 samples sent at 1 kHz, three whole laps."""
    import socket

    created: list[LiveTelemetry] = []

    class Listener(LiveTelemetry):
        def __init__(self, *args, **kwargs) -> None:
            super().__init__(*args, **kwargs)
            created.append(self)

    monkeypatch.setattr(capture_module, "LiveTelemetry", Listener)
    monkeypatch.setattr(_state, "STOP_REQUESTED", False)
    out = tmp_path / "stint.csv"
    stop_file = tmp_path / ".stop"
    total = 1700

    def send_all() -> None:
        while not created or not created[0]._tasks:
            time.sleep(0.01)
        live = created[0]
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
            for i in range(total):
                time_ms = 10_000 + i * 10
                ruler = (900.0 + i * 2.0) % 1000.0
                sender.sendto(_outsim2(time_ms, ruler), ("127.0.0.1", live.outsim_port))
                sender.sendto(outgauge_pack(time_ms), ("127.0.0.1", live.outgauge_port))
                time.sleep(0.001)
        time.sleep(0.3)
        stop_file.write_text("stop", encoding="utf-8")

    sender_thread = threading.Thread(target=send_all)
    sender_thread.start()
    try:
        args = capture_args(
            out,
            outsim_port=0,
            outgauge_port=0,
            insim_host=None,
            per_lap=True,
            include_out_lap=True,
            stop_file=stop_file,
        )
        assert await asyncio.wait_for(_cmd_capture(args), 60) == 0
    finally:
        sender_thread.join(30)

    assert len(data_rows(out)) == total
    # The 50 samples before the first crossing last half a second: no file.
    assert _lap_files(tmp_path) == {"lap01": 500, "lap02": 500, "lap03": 500, "lap04": 150}


@pytest.mark.parametrize("flag", ["no_csv"])
def test_overlay_only_mode_has_no_files(tmp_path, flag):
    session, out = _session(tmp_path, **{flag: True})
    drive = Drive(ctx=None)
    drive.run(100 + 1000 + 100)

    _feed(session, drive)
    session.finish()

    assert session.files is None and list(tmp_path.iterdir()) == []
    assert "overlay-only mode: no CSV written." in out.getvalue()
