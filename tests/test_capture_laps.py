"""How the ``capture`` command cuts a drive into per-lap files.

Scripted drives from :mod:`tests._capture_sim`: 1000 m track, 5 m per
sample, so a lap is 200 samples and 20.000 s.
"""

from __future__ import annotations

from lfs_telemetry.cli.capture import _cmd_capture
from tests._capture_sim import Drive, FakeLive, capture_args, data_rows, new_context


def _lap_files(folder) -> dict[str, int]:
    """Rows of every per-lap file in ``folder``, by the ``lapNN`` in its name."""
    return {
        path.stem.rsplit("_", 1)[-1]: len(data_rows(path))
        for path in sorted(folder.glob("*_lap*.csv"))
    }


async def test_a_studio_capture_streams_each_lap_as_it_ends(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=new_context())  # starts 100 m before the line
    drive.run(100 + 2000 + 100)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    args = capture_args(out, per_lap=True, include_out_lap=True)
    assert await _cmd_capture(args) == 0

    # Each file ends where the IS_LAP was noticed, two samples after the line.
    assert _lap_files(tmp_path) == {"lap00": 22, "lap01": 200, "lap02": 200}
    assert len(data_rows(out)) == 440
    names = sorted(p.name for p in tmp_path.glob("*_lap*.csv"))
    assert all(name.startswith("stint_") and "_XFG_BL1_lap" in name for name in names)
    err = capsys.readouterr().err
    assert "out-lap complete, starting flying laps (skipping 0 warmup, recording all)" in err
    assert "[capture] flying lap 1 complete (20.000s)" in err
    assert "[capture] flying lap 2 complete (20.000s)" in err
    assert err.count("(streaming)") == 3
    assert "flush: 3 lap(s) already streamed; nothing new to write." in err
    assert f"[capture] wrote 440 rows to {out}" in err


async def test_a_lap_limit_stops_after_that_many_flying_laps(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=new_context())
    drive.run(100 + 5000)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    assert await _cmd_capture(capture_args(out, per_lap=True, laps=2)) == 0

    # Without --include-out-lap the run to the line gets no file of its own.
    assert _lap_files(tmp_path) == {"lap01": 200, "lap02": 200}
    assert len(data_rows(out)) == 423
    assert "[capture] flying lap 2/2 complete (20.000s)" in capsys.readouterr().err


async def test_warmup_laps_and_the_out_lap_can_be_discarded(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=new_context())
    drive.run(100 + 5000)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    args = capture_args(out, per_lap=True, laps=1, warmup_laps=1, trim_out_lap=True)
    assert await _cmd_capture(args) == 0

    assert _lap_files(tmp_path) == {"lap01": 200}
    assert len(data_rows(out)) == 201
    err = capsys.readouterr().err
    assert "out-lap complete, starting flying laps (skipping 1 warmup, recording 1)" in err
    assert "[capture] warmup lap done, 0 more to skip" in err


async def test_no_aggregate_leaves_only_the_lap_files(tmp_path, monkeypatch):
    drive = Drive(ctx=new_context())
    drive.run(100 + 1000 + 100)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    await _cmd_capture(capture_args(out, per_lap=True, no_aggregate=True))

    assert not out.exists()
    assert _lap_files(tmp_path) == {"lap01": 200}


async def test_without_lap_packets_the_laps_are_cut_when_the_capture_stops(
    tmp_path, monkeypatch, capsys
):
    drive = Drive(ctx=new_context())
    drive.run(100 + 2000 + 100, lap_packet=False)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    await _cmd_capture(capture_args(out, per_lap=True, include_out_lap=True))

    assert _lap_files(tmp_path) == {"lap00": 20, "lap01": 200, "lap02": 200}
    err = capsys.readouterr().err
    assert "WARNING: no IS_LAP packet received" in err
    assert "(streaming)" not in err


async def test_a_race_restart_starts_the_lap_count_again(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=new_context())
    drive.run(100 + 500)
    drive.restart()
    drive.run(50 + 1000 + 100)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    await _cmd_capture(capture_args(out, per_lap=True, include_out_lap=True))

    err = capsys.readouterr().err
    assert "lap counter reset detected (1 -> 0); resyncing" in err
    assert err.count("out-lap complete") == 2
