"""Every file the capture writes says what it is in its ``# meta`` line.

Writer side of OPT-10 / ERR-24: the catalog should not have to read a file
to know whether it is a lap or a whole session, how many rows it has, which
lap it is and what LFS timed it at.
"""

from __future__ import annotations

import io
import re
import subprocess
import sys
from pathlib import Path

import pytest

from lfs_telemetry.capture import CaptureOptions, CaptureSession, StatusReporter
from lfs_telemetry.cli.capture import _cmd_capture
from lfs_telemetry.telemetry.csv_meta import parse_preamble, read_preamble
from lfs_telemetry.telemetry.lap_files import (
    META_WIDTH,
    StreamedCsv,
    reserved_meta_line,
)
from lfs_telemetry.telemetry.lap_slicer import reslice_csv, write_per_lap_files
from lfs_telemetry.telemetry.replay import read_csv_dataframe, write_csv_replay
from tests._capture_sim import (
    Drive,
    FakeLive,
    capture_args,
    data_rows,
    feed,
    new_context,
)
from tests._fake_insim import is_lap, is_npl, is_rst, is_sta

REPO = Path(__file__).resolve().parents[1]
_ISO_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def _lap_metas(folder: Path) -> dict[str, dict]:
    return {
        path.stem.rsplit("_", 1)[-1]: read_preamble(path).meta
        for path in sorted(folder.glob("*_lap*.csv"))
    }


def _facts(meta: dict) -> dict:
    """A meta object without the time it was written."""
    return {key: value for key, value in meta.items() if key != "created_utc"}


async def _capture(tmp_path, monkeypatch, drive: Drive, **options) -> Path:
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "live" / "stint.csv"
    options.setdefault("include_out_lap", True)
    args = capture_args(out, per_lap=True, **options)
    if drive.ctx is None:
        args.insim_host = None
    assert await _cmd_capture(args) == 0
    return out


def _grid_race() -> Drive:
    drive = Drive(ctx=new_context(), start_m=930.0)
    drive.run(70, lap_packet=False)  # grid to line
    drive.run(1000, lap_packet=False)
    drive.packets(is_lap(1, ltime=27_000), after=2)  # race lap 1, from the lights
    drive.run(1000 + 300)
    return drive


async def test_the_session_file_says_what_it_is(tmp_path, monkeypatch):
    session = await _capture(tmp_path, monkeypatch, _grid_race())

    pre = read_preamble(session)

    assert pre.is_ours
    assert _facts(pre.meta) == {
        "kind": "session",
        "samples": 474,
        "car": "XFG",
        "track": "BL1",
        "duration_s": 47.3,
    }
    assert _ISO_UTC.match(pre.meta["created_utc"])
    assert len(data_rows(session)) == 474


async def test_each_lap_file_says_which_lap_it_is_and_its_official_time(tmp_path, monkeypatch):
    session = await _capture(tmp_path, monkeypatch, _grid_race())

    metas = _lap_metas(session.parent)

    common = {"kind": "lap", "car": "XFG", "track": "BL1"}
    assert {name: _facts(meta) for name, meta in metas.items()} == {
        # The run from the grid to the line: not a lap.
        "lap00": {**common, "lap_index": 0, "samples": 14, "complete": False, "duration_s": 1.3},
        # Line to line in 20 s; LFS times race lap 1 from the green light.
        "lap01": {
            **common,
            "lap_index": 1,
            "samples": 200,
            "complete": True,
            "duration_s": 19.9,
            "lap_time_ms": 27_000,
        },
        "lap02": {
            **common,
            "lap_index": 2,
            "samples": 200,
            "complete": True,
            "duration_s": 19.9,
            "lap_time_ms": 20_000,
        },
        # Cut short by the stop.
        "lap03": {**common, "lap_index": 3, "samples": 60, "complete": False, "duration_s": 5.9},
    }
    assert all(_ISO_UTC.match(meta["created_utc"]) for meta in metas.values())
    for path in session.parent.glob("*_lap*.csv"):
        meta = read_preamble(path).meta
        assert meta["samples"] == len(data_rows(path)) == len(read_csv_dataframe(path))
        assert path.name.endswith(f"_lap{meta['lap_index']:02d}.csv")


async def test_without_insim_there_is_no_track_and_no_official_time(tmp_path, monkeypatch):
    drive = Drive(ctx=None)
    drive.run(100 + 1000 + 100)
    session = await _capture(tmp_path, monkeypatch, drive)

    assert _facts(read_preamble(session).meta) == {
        "kind": "session",
        "samples": 240,
        "car": "XFG",
        "duration_s": 23.9,
    }
    # What is not known is left out, not written as null.
    assert _facts(_lap_metas(session.parent)["lap01"]) == {
        "kind": "lap",
        "car": "XFG",
        "lap_index": 1,
        "samples": 200,
        "complete": True,
        "duration_s": 19.9,
    }


async def test_reslice_writes_the_same_meta_as_the_capture(tmp_path, monkeypatch):
    drive = _grid_race()
    drive.restart(grid_m=930.0)
    drive.run(70, lap_packet=False)
    drive.run(1000 + 200)
    session = await _capture(tmp_path, monkeypatch, drive)

    reslice_csv(session, out_dir=tmp_path / "again", include_out_lap=True)

    live = {name: _facts(meta) for name, meta in _lap_metas(session.parent).items()}
    again = {name: _facts(meta) for name, meta in _lap_metas(tmp_path / "again").items()}
    assert again == live
    assert [live[name]["complete"] for name in sorted(live)] == [
        False,
        True,
        True,
        False,  # abandoned at the restart
        False,  # grid to line again
        True,
        False,
    ]


async def test_each_lap_says_the_track_it_was_driven_on(tmp_path, monkeypatch):
    """One capture, two sessions: the second on another track."""
    ctx = new_context()
    drive = Drive(ctx=ctx)
    drive.run(100 + 1000 + 300)
    drive.do(lambda: feed(ctx, is_sta(track=b"AS3", view_plid=1), is_rst(track=b"AS3")))
    drive.teleport(900.0)
    drive.run(100 + 1000 + 300)
    session = await _capture(tmp_path, monkeypatch, drive)

    metas = _lap_metas(session.parent)

    assert [metas[name]["track"] for name in sorted(metas)] == [
        "BL1",
        "BL1",
        "BL1",
        "AS3",
        "AS3",
        "AS3",
    ]
    for path in session.parent.glob("*_lap*.csv"):
        meta = read_preamble(path).meta
        assert path.name.endswith(f"_XFG_{meta['track']}_lap{meta['lap_index']:02d}.csv")
    assert read_preamble(session).meta["track"] == "BL1"


@pytest.mark.parametrize("restart", [True, False])
async def test_switch_to_a_shorter_track_with_ai(tmp_path, monkeypatch, restart):
    """Same driver slot, different track and car. A state update can precede IS_RST."""
    drive = Drive(ctx=new_context())
    drive.run(1400)
    drive.packets(is_sta(track=b"AS3", view_plid=1))
    if restart:
        drive.packets(is_rst(track=b"AS3"))
    drive.packets(
        is_npl(1, cname=b"FZR", num_p=2),
        is_npl(2, ptype=2, pname=b"AI", cname=b"XRT", num_p=2),
    )
    start = len(drive.samples)
    drive.track_m = 400
    drive.teleport(300).run(800)
    for sample in drive.samples[start:]:
        sample.outgauge.car = "FZR"

    session = await _capture(tmp_path, monkeypatch, drive)
    paths = {read_preamble(p).meta["lap_index"]: p for p in session.parent.glob("*_lap*.csv")}
    assert sorted(paths) == list(range(6))
    for i, path in paths.items():
        tag = "XFG_BL1" if i < 3 else "FZR_AS3"
        assert path.name.endswith(f"_{tag}_lap{i:02d}.csv")
        meta = read_preamble(path).meta
        assert f"{meta['car']}_{meta['track']}" == tag
        assert meta["complete"] is (i in (1, 4))
    assert len(data_rows(paths[4])) == 80
    again = reslice_csv(session, out_dir=tmp_path / "again", session_tag="test")
    assert [path.name for path, _, _ in again] == ["stint_test_lap01.csv", "stint_test_lap04.csv"]
    for path, lap, _ in again:
        assert data_rows(path) == data_rows(paths[lap.lap_index])
        assert _facts(read_preamble(path).meta) == _facts(read_preamble(paths[lap.lap_index]).meta)


async def test_next_session_waits_for_its_own_identity(tmp_path, monkeypatch):
    ctx = new_context()
    drive = Drive(ctx=ctx)
    drive.run(1400)
    drive.packets(is_rst(track=b""), is_sta(track=b"", view_plid=1))
    start = len(drive.samples)
    drive.teleport(900).run(40)
    missing_until = len(drive.samples)
    for sample in drive.samples[start:]:
        sample.outgauge.car = ""
    drive.packets(is_sta(track=b"SO4", view_plid=1))
    drive.run(60 + 1000 + 300)
    for sample in drive.samples[missing_until:]:
        sample.outgauge.car = "FBM"
    session = await _capture(tmp_path, monkeypatch, drive)
    paths = list(session.parent.glob("*_FBM_SO4_lap03.csv"))
    assert len(paths) == 1
    assert read_preamble(paths[0]).meta["track"] == "SO4"
    reslice_csv(session, out_dir=tmp_path / "again", include_out_lap=True)
    assert _facts(_lap_metas(tmp_path / "again")["lap03"]) == _facts(read_preamble(paths[0]).meta)


async def test_new_stint_gets_its_own_start_time_and_car_in_the_same_slot(tmp_path, monkeypatch):
    # One runner waiting for LFS, then two cars with the same PLID and no restart packet.
    stamps = iter(["20261223-235958", "20261223-235959", "20261224-000157"])
    monkeypatch.setattr("lfs_telemetry.capture.store.timestamp_tag", lambda: next(stamps))
    drive = Drive(ctx=new_context())
    drive.run(1400)
    start = len(drive.samples)
    drive.packets(is_npl(1, cname=b"FBM"))
    drive.teleport(900).run(1400)
    for sample in drive.samples[start:]:
        sample.outgauge.car = "FBM"
    session = await _capture(tmp_path, monkeypatch, drive, lap_stem="Test race")
    assert {p.name for p in session.parent.glob("*_lap*.csv")} == {
        *(f"Test_race_20261223-235959_XFG_BL1_lap{i:02d}.csv" for i in range(3)),
        *(f"Test_race_20261224-000157_FBM_BL1_lap{i:02d}.csv" for i in range(3, 6)),
    }
    assert [lap.lap_index for _, lap, _ in reslice_csv(session)] == [1, 4]


# ---------------------------------------------------------------------------
# A capture that discards its first laps
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("options", "first_lap", "laps"),
    [
        ({"trim_out_lap": True}, 1, ["lap01", "lap02", "lap03", "lap04"]),
        ({"warmup_laps": 2}, 3, ["lap03", "lap04"]),
    ],
)
async def test_a_trimmed_session_file_says_at_which_lap_it_starts(
    tmp_path, monkeypatch, options, first_lap, laps
):
    drive = Drive(ctx=new_context())
    drive.run(100 + 3000 + 300)
    session = await _capture(tmp_path, monkeypatch, drive, include_out_lap=False, **options)
    live = _lap_metas(session.parent)
    assert sorted(live) == laps[:-1]  # the lap cut by the stop has no file

    assert read_preamble(session).meta["first_lap_index"] == first_lap

    # reslice numbers the laps as the capture did, and knows the file
    # starts at the line: its first lap is complete.
    written = reslice_csv(session, out_dir=tmp_path / "again", include_out_lap=True)
    assert [path.stem.rsplit("_", 1)[-1] for path, _, _ in written] == laps
    assert written[0][1].complete
    again = _lap_metas(tmp_path / "again")
    assert {name: _facts(again[name]) for name in live} == {
        name: _facts(meta) for name, meta in live.items()
    }


async def test_trimming_waits_for_a_lap_that_starts_at_the_line(tmp_path, monkeypatch):
    """A restart before the first crossing: what follows is still a run to the line."""
    drive = Drive(ctx=new_context(), start_m=500.0)
    drive.run(200)
    drive.restart(grid_m=900.0)
    drive.run(100 + 1000 + 100)
    session = await _capture(tmp_path, monkeypatch, drive, include_out_lap=False, trim_out_lap=True)

    assert read_preamble(session).meta["first_lap_index"] == 2
    assert len(data_rows(session)) == 220
    assert sorted(_lap_metas(session.parent)) == ["lap02"]


# ---------------------------------------------------------------------------
# A capture that is killed
# ---------------------------------------------------------------------------


def test_the_files_of_a_killed_capture_still_say_what_they_are(tmp_path):
    script = f"""
import time
from pathlib import Path
from lfs_telemetry.capture import CaptureOptions, CaptureSession
from tests._capture_sim import Drive

session = CaptureSession(CaptureOptions(
    output=Path({str(tmp_path / "stint.csv")!r}), per_lap=True, include_out_lap=True))
drive = Drive(ctx=None)
drive.run(100 + 1000 + 300)
for sample in drive.arrivals():
    session.handle_sample(sample)
session.files.sync()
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

    # The line reserved when the file was opened: no count, no duration.
    session_meta = read_preamble(tmp_path / "stint.csv").meta
    assert _facts(session_meta) == {"kind": "session", "car": "XFG"}
    assert _ISO_UTC.match(session_meta["created_utc"])
    assert len(read_csv_dataframe(tmp_path / "stint.csv")) == 280
    # The laps that had ended are whole, meta included.
    assert _facts(_lap_metas(tmp_path)["lap01"])["samples"] == 200
    (part,) = tmp_path.glob("*.part")
    assert read_preamble(part).meta == {"kind": "lap", "lap_index": 2, "car": "XFG"}


# ---------------------------------------------------------------------------
# The reserved line
# ---------------------------------------------------------------------------


def test_the_meta_line_has_a_fixed_width_and_is_rewritten_in_place(tmp_path):
    path = tmp_path / "s.csv"
    out = StreamedCsv(path, "# lfs-telemetry telemetry schema=1.1\n", "a,b\r\n", {"kind": "lap"})
    out.write("1,2\r\n")
    out.flush()
    before = path.read_bytes()

    out.close({"kind": "lap", "samples": 1, "lap_time_ms": 91_234, "complete": True})
    out.close()  # closing twice is harmless
    after = path.read_bytes()

    assert len(before) == len(after)
    lines = after.decode("utf-8").split("\n")
    assert len(lines[1]) == META_WIDTH - 1
    assert lines[1].startswith('# meta {"complete":true,"kind":"lap","lap_time_ms":91234')
    assert lines[2:] == ["a,b\r", "1,2\r", ""]
    assert parse_preamble(after.decode("utf-8")).meta == {
        "kind": "lap",
        "samples": 1,
        "lap_time_ms": 91_234,
        "complete": True,
    }


def test_a_meta_line_that_would_not_fit_loses_its_least_important_keys():
    line = reserved_meta_line(
        {"kind": "lap", "samples": 5, "car": "C" * 300, "track": "T" * 300, "lap_index": 3}
    )

    assert len(line) == META_WIDTH and line.endswith("\n")
    assert parse_preamble(line).meta == {"kind": "lap", "samples": 5, "lap_index": 3}


def test_a_file_without_a_schema_line_gets_its_meta_first(tmp_path):
    path = tmp_path / "s.csv"
    out = StreamedCsv(path, "", "a\n", {"kind": "lap"})
    out.write("1\n")
    out.close({"kind": "lap", "samples": 1})

    assert path.read_text(encoding="utf-8").startswith('# meta {"kind":"lap","samples":1}')
    assert read_csv_dataframe(path)["a"].tolist() == [1]


# ---------------------------------------------------------------------------
# The other writers
# ---------------------------------------------------------------------------


def test_write_csv_replay_describes_what_it_wrote(tmp_path):
    drive = Drive(ctx=new_context())
    drive.run(100)
    samples = drive.recorded()
    path = tmp_path / "plain.csv"

    assert write_csv_replay(path, samples) == 20

    meta = read_preamble(path).meta
    assert _facts(meta) == {"samples": 20, "car": "XFG", "track": "BL1", "duration_s": 1.9}
    assert _ISO_UTC.match(meta["created_utc"])

    write_csv_replay(path, samples, meta={"kind": "lap", "lap_index": 7, "complete": False})
    assert _facts(read_preamble(path).meta) == {
        "kind": "lap",
        "lap_index": 7,
        "complete": False,
        "samples": 20,
        "car": "XFG",
        "track": "BL1",
        "duration_s": 1.9,
    }


def test_per_lap_files_written_from_samples_carry_the_lap_facts(tmp_path):
    drive = Drive(ctx=new_context())
    drive.run(100 + 1000 + 100)

    write_per_lap_files(drive.recorded(), out_dir=tmp_path, stem="cap", include_out_lap=True)

    assert {name: _facts(meta) for name, meta in _lap_metas(tmp_path).items()} == {
        "lap00": {
            "kind": "lap",
            "lap_index": 0,
            "lap_time_ms": 2_000,  # LFS timed the lap that ended there
            "complete": False,
            "samples": 20,
            "car": "XFG",
            "track": "BL1",
            "duration_s": 1.9,
        },
        "lap01": {
            "kind": "lap",
            "lap_index": 1,
            "lap_time_ms": 20_000,
            "complete": True,
            "samples": 200,
            "car": "XFG",
            "track": "BL1",
            "duration_s": 19.9,
        },
        "lap02": {
            "kind": "lap",
            "lap_index": 2,
            "complete": False,
            "samples": 20,
            "car": "XFG",
            "track": "BL1",
            "duration_s": 1.9,
        },
    }


def test_the_session_object_needs_no_command_to_write_its_meta(tmp_path):
    session = CaptureSession(
        CaptureOptions(output=tmp_path / "stint.csv"), status=StatusReporter(io.StringIO())
    )
    drive = Drive(ctx=None)
    drive.run(100)
    for sample in drive.arrivals():
        session.handle_sample(sample)
    session.finish()

    assert _facts(read_preamble(tmp_path / "stint.csv").meta) == {
        "kind": "session",
        "samples": 20,
        "car": "XFG",
        "duration_s": 1.9,
    }
