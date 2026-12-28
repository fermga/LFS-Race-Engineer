"""``reslice`` gives back the per-lap files of a capture (ERR-49).

It used to rebuild every sample from the session file, dropping 30 of the
112 columns on the way, and to look for laps in ``current_lap_dist_m``,
which is 0 for the whole first lap of a race: on a real stint it found no
lap at all.
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from lfs_telemetry.cli import main
from lfs_telemetry.cli.capture import _cmd_capture
from lfs_telemetry.telemetry.lap_slicer import reslice_csv
from lfs_telemetry.telemetry.replay import SCHEMA_COLUMNS, read_csv_replay, write_csv_replay
from tests._capture_sim import Drive, FakeLive, capture_args, column, data_rows, new_context
from tests._fake_insim import is_lap


def _laps(folder: Path) -> dict[str, list[str]]:
    """Every per-lap file of ``folder``: its lines from the header on."""
    out = {}
    for path in sorted(folder.glob("*_lap*.csv")):
        lines = path.read_text(encoding="utf-8").splitlines()
        out[path.stem.rsplit("_", 1)[-1]] = [line for line in lines if not line.startswith("#")]
    return out


async def _capture(tmp_path, monkeypatch, drive: Drive, **options) -> Path:
    """Run the capture command on ``drive``; return its session file."""
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "live" / "stint.csv"
    args = capture_args(out, per_lap=True, include_out_lap=True, **options)
    assert await _cmd_capture(args) == 0
    return out


def _eventful_drive() -> Drive:
    """A race from the grid, a restart, a visit to the pits."""
    drive = Drive(ctx=new_context(), start_m=930.0, travelled_zero=True)
    drive.run(70, lap_packet=False)  # grid to line: no IS_LAP
    drive.run(1000, lap_packet=False)
    drive.packets(is_lap(1, ltime=27_000), after=2)  # race lap 1, from the lights
    drive.run(1000 + 400)
    drive.restart(grid_m=930.0)
    drive.run(70, lap_packet=False)
    drive.run(1000 + 300)
    drive.teleport(850.0)
    drive.run(150 + 1000 + 500)
    return drive


async def test_reslice_writes_the_files_the_capture_wrote(tmp_path, monkeypatch):
    session = await _capture(tmp_path, monkeypatch, _eventful_drive())
    live = _laps(session.parent)
    assert sorted(live) == [f"lap{n:02d}" for n in range(9)]

    out_dir = tmp_path / "resliced"
    written = reslice_csv(session, out_dir=out_dir, include_out_lap=True)

    # The same laps with the same numbers, and every line of every file.
    assert _laps(out_dir) == live
    assert [(lap.lap_index, lap.complete, lap.lap_ms) for _, lap, _ in written] == [
        (0, False, None),  # grid to line
        (1, True, 27_000),  # line to line; LFS counts from the lights
        (2, True, 20_000),
        (3, False, None),  # abandoned at the restart
        (4, False, None),  # grid to line again
        (5, True, 20_000),
        (6, False, 9_000),  # the lap with the visit to the pits: timed, not whole
        (7, True, 20_000),
        (8, False, None),  # cut by the end
    ]
    assert [rows for _, _, rows in written] == [len(lines) - 1 for lines in live.values()]


async def test_the_laps_and_their_official_times(tmp_path, monkeypatch):
    session = await _capture(tmp_path, monkeypatch, _eventful_drive())

    written = reslice_csv(session, out_dir=tmp_path / "out")

    # Only the complete laps without --include-out-lap; the numbers stay.
    assert [(p.name, lap.lap_index, lap.lap_ms) for p, lap, _ in written] == [
        ("stint_lap01.csv", 1, 27_000),
        ("stint_lap02.csv", 2, 20_000),
        ("stint_lap05.csv", 5, 20_000),
        ("stint_lap07.csv", 7, 20_000),
    ]
    assert all(lap.complete and lap.duration_s == 20.0 for _, lap, _ in written)


async def test_no_column_is_lost(tmp_path, monkeypatch):
    drive = Drive(ctx=new_context())
    drive.run(100 + 1000 + 100)
    session = await _capture(tmp_path, monkeypatch, drive)

    ((path, lap, rows),) = reslice_csv(session, out_dir=tmp_path / "out")

    assert (lap.start_idx, lap.end_idx, rows) == (20, 220, 200)
    with path.open(encoding="utf-8", newline="") as fp:
        assert fp.readline().startswith("# lfs-telemetry telemetry schema=")
        assert fp.readline().startswith("# meta {")
        table = list(csv.DictReader(fp))
    assert list(table[0]) == list(SCHEMA_COLUMNS)
    for name in SCHEMA_COLUMNS:
        assert [row[name] for row in table] == column(session, name)[20:220], name
    # The ones that used to come out empty.
    for name in ("steer_torque_nm", "engine_ang_vel_rads", "input_throttle", "ctx_track"):
        assert table[0][name] != "", name
    assert table[0]["ctx_view_lap_count"] == "0" and table[-1]["ctx_view_lap_count"] == "1"


async def test_a_session_file_cut_short_by_a_kill_is_still_resliced(tmp_path, monkeypatch):
    drive = Drive(ctx=new_context())
    drive.run(100 + 1000 + 100)
    session = await _capture(tmp_path, monkeypatch, drive)
    whole = session.read_bytes()
    cut = tmp_path / "cut.csv"
    cut.write_bytes(whole[: len(whole) - 150])  # the last row loses its end

    written = reslice_csv(cut, out_dir=tmp_path / "out", include_out_lap=True)

    assert [(lap.lap_index, rows) for _, lap, rows in written] == [(0, 20), (1, 200), (2, 19)]
    assert len(list(read_csv_replay(cut))) == 239


async def test_a_file_from_before_the_session_column_is_cut_the_same(tmp_path, monkeypatch):
    session = await _capture(tmp_path, monkeypatch, _eventful_drive())
    old = tmp_path / "old.csv"
    with (
        session.open(encoding="utf-8", newline="") as src,
        old.open("w", encoding="utf-8", newline="") as dst,
    ):
        dst.write(src.readline())  # the schema line
        src.readline()  # no "# meta" line either, in those days
        reader = csv.reader(src)
        writer = csv.writer(dst)
        for row in reader:
            writer.writerow(row[:-1])  # ctx_session_generation is the last column

    written = reslice_csv(old, out_dir=tmp_path / "out")

    # Without the column the restart is found by the lap count going back.
    assert [(lap.lap_index, lap.lap_ms) for _, lap, _ in written] == [
        (1, 27_000),
        (2, 20_000),
        (5, 20_000),
        (7, 20_000),
    ]


def test_rows_are_copied_as_they_are(tmp_path):
    """Cells that need quoting, and columns this version does not know."""
    src = tmp_path / "odd.csv"
    lines = ["# lfs-telemetry telemetry schema=1.1\r\n", "time_ms,car,indexed_distance_m,extra\r\n"]
    for i in range(60):
        lines.append(f'{i * 100},"A,""B""",{(900 + i * 5) % 1000}.5,x{i}\r\n')
    src.write_bytes("".join(lines).encode("utf-8"))

    written = reslice_csv(src, out_dir=tmp_path / "out", include_out_lap=True)

    assert [(lap.lap_index, rows) for _, lap, rows in written] == [(0, 20), (1, 40)]
    first = written[0][0].read_bytes().decode("utf-8").splitlines(keepends=True)
    assert first[0] == lines[0] and first[1].startswith("# meta {")
    assert first[2:] == lines[1:22]


def test_a_file_that_is_not_a_capture_is_refused(tmp_path):
    other = tmp_path / "other.csv"
    other.write_text("a,b\n1,2\n", encoding="utf-8")

    with pytest.raises(ValueError, match="time_ms"):
        reslice_csv(other)


async def test_samples_read_back_are_written_the_same(tmp_path, monkeypatch):
    """``read_csv_replay`` restores every column, the race context included."""
    session = await _capture(tmp_path, monkeypatch, _eventful_drive())

    samples = list(read_csv_replay(session))
    again = tmp_path / "again.csv"
    write_csv_replay(again, samples)

    assert data_rows(again) == data_rows(session)
    assert samples[0].outsim2 is not None and samples[0].outsim2.steer_torque_nm == -3.5
    assert samples[-1].context is not None and samples[-1].context.track == "BL1"


def test_a_file_with_lap_distances_but_no_wheels_keeps_them(tmp_path):
    src = tmp_path / "basic.csv"
    src.write_text(
        "time_ms,car,speed_ms,current_lap_dist_m,indexed_distance_m\n"
        "100,XFG,30.5,12.5,13.25\n"
        "110,XFG,,,\n",
        encoding="utf-8",
    )

    first, second = read_csv_replay(src)

    assert first.outsim2 is not None and first.outsim2.wheels is None
    assert (first.outsim2.current_lap_dist_m, first.outsim2.indexed_distance_m) == (12.5, 13.25)
    assert second.outsim2 is None and second.outgauge.speed_ms == 0.0
    assert first.context is None


# ---------------------------------------------------------------------------
# The command
# ---------------------------------------------------------------------------


async def test_the_reslice_command(tmp_path, monkeypatch, capsys):
    session = await _capture(tmp_path, monkeypatch, _eventful_drive())
    capsys.readouterr()

    assert main(["reslice", str(session), "--out-dir", str(tmp_path / "a")]) == 0
    out = capsys.readouterr().out
    assert out.count("[reslice] wrote") == 4
    assert "stint_lap01.csv [ruler=995.0m, dur=20.00s] (27.000s)" in out
    assert "not a complete lap" not in out

    argv = ["reslice", str(session), "--out-dir", str(tmp_path / "b"), "--include-out-lap"]
    argv += ["--stem", "again", "--session-tag", "T"]
    assert main(argv) == 0
    out = capsys.readouterr().out
    assert "again_T_lap00.csv" in out and "[not a complete lap]" in out
    assert _laps(tmp_path / "b") == _laps(session.parent)


def test_the_command_reports_a_missing_file_and_a_file_without_laps(tmp_path, capsys):
    assert main(["reslice", str(tmp_path / "nope.csv")]) == 2
    assert "does not exist" in capsys.readouterr().err

    short = tmp_path / "short.csv"
    short.write_text("time_ms,indexed_distance_m\n0,10\n100,15\n", encoding="utf-8")
    assert main(["reslice", str(short)]) == 1
    assert "no complete lap found" in capsys.readouterr().err


def test_the_command_says_when_the_file_is_not_a_capture(tmp_path, capsys):
    """Another CSV, an empty file and a binary one ended in a traceback."""
    other = tmp_path / "other.csv"
    other.write_text("a,b\n1,2\n", encoding="utf-8")
    empty = tmp_path / "empty.csv"
    empty.write_bytes(b"")
    binary = tmp_path / "lap.raf"
    binary.write_bytes(b"LFSRAF\x00\xff\xfe\x80" * 40)

    for path in (other, empty, binary):
        assert main(["reslice", str(path)]) == 2
        assert f"[reslice] {path}: not a telemetry CSV" in capsys.readouterr().err
    # Nothing holds the files any more: they can be removed at once.
    for path in (other, empty, binary):
        path.unlink()


def test_the_command_says_when_it_cannot_write_the_laps(tmp_path, capsys):
    session = tmp_path / "stint.csv"
    rows = [f"{i * 100},{(900 + i * 5) % 1000}.5\n" for i in range(60)]
    session.write_text("time_ms,indexed_distance_m\n" + "".join(rows), encoding="utf-8")
    taken = tmp_path / "taken"
    taken.write_text("a file where the folder should be", encoding="utf-8")

    code = main(["reslice", str(session), "--out-dir", str(taken / "laps"), "--include-out-lap"])

    assert code == 1
    err = capsys.readouterr().err
    assert "[reslice] failed: " in err and "Traceback" not in err


# ---------------------------------------------------------------------------
# The real capture
# ---------------------------------------------------------------------------


def test_the_real_stint_gives_back_its_two_laps_with_every_column(tmp_path):
    from tests.synth import real_lap_csv

    folder = real_lap_csv("_lap00.csv").parent
    session = next(p for p in folder.glob("*.csv") if "_lap" not in p.name)

    written = reslice_csv(session, out_dir=tmp_path)

    assert [(lap.lap_index, lap.start_idx, lap.end_idx) for _, lap, _ in written] == [
        (1, 497, 11205),
        (2, 11205, 21840),
    ]
    rows = data_rows(session)
    for path, lap, count in written:
        assert data_rows(path) == rows[lap.start_idx : lap.end_idx]
        assert count == lap.end_idx - lap.start_idx
        with path.open(encoding="utf-8", newline="") as fp:
            header = next(line for line in fp if not line.startswith("#"))
            assert len(next(csv.reader([header]))) == 112
