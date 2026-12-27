"""How the ``capture`` command cuts a drive into per-lap files (ERR-48).

Scripted drives from :mod:`tests._capture_sim`: 1000 m track, 5 m per
sample, so a lap is 200 samples and 20.000 s. The rule itself is tested in
``tests/test_lap_slicer.py``; here it is the command that is watched: which
files it writes while it runs and when it stops, and that they are the
ones the same rule gives for the recorded samples.
"""

from __future__ import annotations

import time
from pathlib import Path

from lfs_telemetry.cli.capture import _cmd_capture
from lfs_telemetry.telemetry.lap_slicer import write_per_lap_files
from tests._capture_sim import Drive, FakeLive, capture_args, data_rows, new_context
from tests._fake_insim import is_lap


def _lap_files(folder: Path) -> dict[str, int]:
    """Rows of every per-lap file in ``folder``, by the ``lapNN`` in its name."""
    return {
        path.stem.rsplit("_", 1)[-1]: len(data_rows(path))
        for path in sorted(folder.glob("*_lap*.csv"))
    }


def _lap_rows(folder: Path) -> dict[str, list[str]]:
    return {
        path.stem.rsplit("_", 1)[-1]: data_rows(path) for path in sorted(folder.glob("*_lap*.csv"))
    }


async def test_a_studio_capture_writes_each_lap_as_it_ends(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=new_context())  # starts 100 m before the line
    drive.run(100 + 2000 + 300)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    args = capture_args(out, per_lap=True, include_out_lap=True)
    assert await _cmd_capture(args) == 0

    # Cut at the line, not where the IS_LAP was noticed two samples later.
    assert _lap_files(tmp_path) == {"lap00": 20, "lap01": 200, "lap02": 200, "lap03": 60}
    assert len(data_rows(out)) == 480
    names = sorted(p.name for p in tmp_path.glob("*_lap*.csv"))
    assert all(name.startswith("stint_") and "_XFG_BL1_lap" in name for name in names)
    err = capsys.readouterr().err
    assert "out-lap complete, starting flying laps (skipping 0 warmup, recording all)" in err
    assert "[capture] flying lap 1 complete (20.000s)" in err
    assert "[capture] flying lap 2 complete (20.000s)" in err
    assert err.count("(streaming)") == 4
    assert f"[capture] wrote 480 rows to {out}" in err
    assert not list(tmp_path.glob("*.part"))


async def test_a_lap_file_is_on_disk_before_the_capture_stops(tmp_path, monkeypatch):
    seen: dict[str, int] = {}

    def look() -> None:
        # The files are written by another thread: give it a moment. Windows can
        # refuse to open one that has just been given its name: it is read again.
        deadline = time.monotonic() + 5.0
        files: dict[str, int] = {}
        while time.monotonic() < deadline:
            try:
                files = _lap_files(tmp_path)
            except OSError:
                files = {}
            if len(files) >= 2:
                break
            time.sleep(0.01)
        seen.update(files)

    drive = Drive(ctx=new_context())
    drive.run(100 + 1000 + 100)
    drive.do(look)
    drive.run(100)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)

    await _cmd_capture(capture_args(tmp_path / "stint.csv", per_lap=True, include_out_lap=True))

    assert seen == {"lap00": 20, "lap01": 200}


async def test_a_race_from_the_grid_gives_each_lap_one_file(tmp_path, monkeypatch, capsys):
    """LFS sends no IS_LAP at the first crossing after a standing start.

    The streamed files used to be numbered by IS_LAP and the ones written
    at the end by distance wraps: the last lap came out twice, as ``lap01``
    and as ``lap02``.
    """
    ctx = new_context()
    drive = Drive(ctx=ctx, start_m=930.0, travelled_zero=True)
    drive.run(70, lap_packet=False)  # from the grid to the line
    drive.run(1000, lap_packet=False)
    drive.packets(is_lap(1, ltime=27_000), after=2)  # race lap 1, from the green light
    drive.run(1000)  # lap 2, with its IS_LAP
    drive.run(50)
    FakeLive.install(monkeypatch, drive.steps, ctx)
    out = tmp_path / "stint.csv"

    await _cmd_capture(capture_args(out, per_lap=True, include_out_lap=True))

    assert _lap_files(tmp_path) == {"lap00": 14, "lap01": 200, "lap02": 200}
    laps = _lap_rows(tmp_path)
    assert laps["lap01"] != laps["lap02"]
    assert laps["lap00"] + laps["lap01"] + laps["lap02"] == data_rows(out)[:414]
    err = capsys.readouterr().err
    assert "flying lap 1 complete (27.000s)" in err
    assert "flying lap 2 complete (20.000s)" in err


async def test_live_files_and_a_slicing_of_the_recorded_samples_are_the_same(tmp_path, monkeypatch):
    """Grid start, a restart, a visit to the pits: one rule, one set of files."""
    ctx = new_context()
    drive = Drive(ctx=ctx, start_m=930.0)
    drive.run(70, lap_packet=False)  # grid to line
    drive.run(1000 + 400)  # one lap and part of the next
    drive.restart(grid_m=930.0)  # /restart: back on the grid
    drive.run(70, lap_packet=False)
    drive.run(1000 + 300)
    drive.teleport(850.0)  # Shift+P, then out of the pit box
    drive.run(150 + 1000 + 500)
    FakeLive.install(monkeypatch, drive.steps, ctx)
    live_dir = tmp_path / "live"

    args = capture_args(live_dir / "stint.csv", per_lap=True, include_out_lap=True)
    assert await _cmd_capture(args) == 0

    # The samples the capture received, each with the context it arrived with.
    offline_dir = tmp_path / "offline"
    written = write_per_lap_files(
        drive.samples, out_dir=offline_dir, stem="stint", include_out_lap=True
    )

    assert [(lap.lap_index, lap.complete) for _, lap, _ in written] == [
        (0, False),  # grid to line
        (1, True),
        (2, False),  # abandoned at the restart
        (3, False),  # grid to line again
        (4, True),
        (5, False),  # the lap with the visit to the pits
        (6, True),
        (7, False),  # cut by the end of the capture
    ]
    assert _lap_rows(live_dir) == _lap_rows(offline_dir)
    assert sum(_lap_files(live_dir).values()) == len(data_rows(live_dir / "stint.csv"))


async def test_a_lap_limit_stops_after_that_many_complete_laps(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=new_context())
    drive.run(100 + 5000)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    assert await _cmd_capture(capture_args(out, per_lap=True, laps=2)) == 0

    # Without --include-out-lap the run to the line gets no file of its own.
    assert _lap_files(tmp_path) == {"lap01": 200, "lap02": 200}
    # The capture ends when the IS_LAP of the second lap arrives.
    assert len(data_rows(out)) == 423
    assert "[capture] flying lap 2/2 complete (20.000s)" in capsys.readouterr().err


async def test_the_samples_after_the_last_lap_of_a_limit_are_not_a_lap_file(tmp_path, monkeypatch):
    drive = Drive(ctx=new_context())
    drive.run(100 + 5000)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)

    args = capture_args(tmp_path / "stint.csv", per_lap=True, laps=1, include_out_lap=True)
    await _cmd_capture(args)

    assert _lap_files(tmp_path) == {"lap00": 20, "lap01": 200}


async def test_warmup_laps_and_the_out_lap_can_be_discarded(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=new_context())
    drive.run(100 + 5000)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    args = capture_args(out, per_lap=True, laps=1, warmup_laps=1, trim_out_lap=True)
    assert await _cmd_capture(args) == 0

    # Lap 0 (to the line) and lap 1 (warm-up) are not recorded at all; the
    # first lap recorded keeps its number.
    assert _lap_files(tmp_path) == {"lap02": 200}
    assert len(data_rows(out)) == 203
    err = capsys.readouterr().err
    assert "out-lap complete, starting flying laps (skipping 1 warmup, recording 1)" in err
    assert "[capture] warmup lap done, 0 more to skip" in err
    assert "[capture] flying lap 1/1 complete (20.000s)" in err


async def test_trimming_the_out_lap_starts_the_session_file_at_the_line(tmp_path, monkeypatch):
    drive = Drive(ctx=new_context())
    drive.run(100 + 1000 + 100)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    await _cmd_capture(capture_args(out, per_lap=True, trim_out_lap=True))

    assert _lap_files(tmp_path) == {"lap01": 200}
    assert len(data_rows(out)) == 220


async def test_no_aggregate_leaves_only_the_lap_files(tmp_path, monkeypatch):
    drive = Drive(ctx=new_context())
    drive.run(100 + 1000 + 100)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    await _cmd_capture(capture_args(out, per_lap=True, no_aggregate=True))

    assert not out.exists()
    assert _lap_files(tmp_path) == {"lap01": 200}


async def test_without_insim_the_laps_are_cut_on_the_ruler(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=None)
    drive.run(100 + 2000 + 100)
    FakeLive.install(monkeypatch, drive.steps, None)
    out = tmp_path / "stint.csv"

    args = capture_args(out, per_lap=True, include_out_lap=True, insim_host=None)
    assert await _cmd_capture(args) == 0

    assert _lap_files(tmp_path) == {"lap00": 20, "lap01": 200, "lap02": 200, "lap03": 20}
    names = sorted(p.name for p in tmp_path.glob("*_lap*.csv"))
    assert all("_XFG_unknown_lap" in name for name in names)  # no InSim, no track name
    err = capsys.readouterr().err
    assert "[capture] flying lap 2 complete\n" in err  # no official time either
    assert "no IS_LAP packet received" not in err


async def test_lap_packets_that_never_come_do_not_hold_the_files_back(
    tmp_path, monkeypatch, capsys
):
    drive = Drive(ctx=new_context())
    drive.run(100 + 2000 + 100, lap_packet=False)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)

    await _cmd_capture(capture_args(tmp_path / "stint.csv", per_lap=True, include_out_lap=True))

    assert _lap_files(tmp_path) == {"lap00": 20, "lap01": 200, "lap02": 200, "lap03": 20}


async def test_a_drive_that_never_reaches_the_line_says_so(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=new_context(), start_m=100.0)
    drive.run(500)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    await _cmd_capture(capture_args(out, per_lap=True, include_out_lap=True))

    assert _lap_files(tmp_path) == {"lap00": 100}
    assert len(data_rows(out)) == 100
    assert "WARNING: no IS_LAP packet received" in capsys.readouterr().err


async def test_a_race_restart_closes_the_lap_and_starts_from_the_grid_again(
    tmp_path, monkeypatch, capsys
):
    drive = Drive(ctx=new_context())
    drive.run(100 + 500)
    drive.restart(grid_m=900.0)
    drive.run(100 + 1000 + 100)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    await _cmd_capture(capture_args(out, per_lap=True, include_out_lap=True))

    assert _lap_files(tmp_path) == {
        "lap00": 20,
        "lap01": 100,  # abandoned
        "lap02": 20,  # grid to line
        "lap03": 200,
        "lap04": 20,
    }
    err = capsys.readouterr().err
    assert "new session detected; the lap in progress is closed as incomplete" in err
    assert err.count("out-lap complete") == 2
    assert "[capture] flying lap 1 complete (20.000s)" in err
    assert "flying lap 2" not in err


async def test_the_followed_car_is_the_viewed_one_never_the_one_with_most_laps(
    tmp_path, monkeypatch, capsys
):
    """Another car completing laps while LFS names no viewed car."""
    from lfs_telemetry.telemetry.protocol.insim import RaceContext
    from tests._capture_sim import feed
    from tests._fake_insim import is_npl, is_sta

    ctx = RaceContext()
    ctx.connected = True
    feed(ctx, is_sta(view_plid=0), is_npl(9, ptype=2))  # an AI car; no view yet
    drive = Drive(ctx=ctx, plid=9, start_m=500.0)
    drive.packets(is_lap(9, ltime=50_000))
    drive.run(100)
    drive.packets(is_lap(9, ltime=51_000))
    drive.run(100)
    FakeLive.install(monkeypatch, drive.steps, ctx)

    await _cmd_capture(capture_args(tmp_path / "stint.csv", per_lap=True, include_out_lap=True))

    err = capsys.readouterr().err
    assert "tracking PLID" not in err
    assert "flying lap" not in err and "out-lap complete" not in err
    assert _lap_files(tmp_path) == {"lap00": 40}
