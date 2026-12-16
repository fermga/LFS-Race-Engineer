"""The ``capture`` command end to end, against a scripted LFS (no network).

The scripts come from :mod:`tests._capture_sim`: a car driving round a
1000 m track at 50 m/s, ten samples per second, with the InSim packets LFS
sends on the way.
"""

from __future__ import annotations

import asyncio
import json
import time

from lfs_telemetry.cli import _state
from lfs_telemetry.cli.capture import _cmd_capture
from tests._capture_sim import (
    Drive,
    FakeLive,
    capture_args,
    data_rows,
    is_spx,
    new_context,
)
from tests._fake_insim import is_mci


def _lap_files(folder) -> dict[str, int]:
    """Rows of every per-lap file in ``folder``, by the ``lapNN`` in its name."""
    return {
        path.stem.rsplit("_", 1)[-1]: len(data_rows(path))
        for path in sorted(folder.glob("*_lap*.csv"))
    }


# ---------------------------------------------------------------------------
# Arguments
# ---------------------------------------------------------------------------


async def test_a_lap_limit_needs_insim(tmp_path, capsys):
    args = capture_args(tmp_path / "stint.csv", laps=2, insim_host=None)

    assert await _cmd_capture(args) == 2
    assert "--laps requires --insim-host" in capsys.readouterr().err


async def test_the_listener_gets_the_ports_and_asks_for_traffic(tmp_path, monkeypatch):
    live = FakeLive.install(monkeypatch, [], None)
    args = capture_args(
        tmp_path / "stint.csv",
        outsim_port=5001,
        outgauge_port=5002,
        outsim_opts=0x1FF,
        bind_host="0.0.0.0",
        insim_port=30000,
        insim_admin="secret",
    )

    assert await _cmd_capture(args) == 0

    (created,) = live.created
    assert created.args == (5001, 5002)
    assert created.kwargs == {
        "bind_host": "0.0.0.0",
        "outsim_opts": 0x1FF,
        "insim_host": "127.0.0.1",
        "insim_port": 30000,
        "insim_admin_password": "secret",
        "insim_connect_retry_interval_s": 0.0,
        "insim_request_mci": True,
        "insim_mci_interval_ms": 100,
    }
    assert created.entered and created.exited


async def test_waiting_on_track_retries_insim(tmp_path, monkeypatch, capsys):
    live = FakeLive.install(monkeypatch, [], None)

    await _cmd_capture(capture_args(tmp_path / "stint.csv", wait_on_track=True))

    assert live.created[0].kwargs["insim_connect_retry_interval_s"] == 2.0
    assert "InSim ready. Waiting for car to start moving" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# What ends a capture
# ---------------------------------------------------------------------------


async def test_nothing_received_writes_nothing(tmp_path, monkeypatch, capsys):
    FakeLive.install(monkeypatch, [], None)
    out = tmp_path / "stint.csv"

    assert await _cmd_capture(capture_args(out)) == 0

    assert not out.exists()
    assert "no samples buffered, nothing to write." in capsys.readouterr().err


async def test_the_stop_flag_ends_the_capture_and_the_file_is_written(
    tmp_path, monkeypatch, capsys
):
    drive = Drive(ctx=new_context())
    drive.run(50)
    drive.do(lambda: setattr(_state, "STOP_REQUESTED", True))
    drive.run(50)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    assert await _cmd_capture(capture_args(out)) == 0

    # The flag is looked at after each sample: one more sample is taken.
    assert len(data_rows(out)) == 11
    err = capsys.readouterr().err
    assert "stop flag set, ending capture loop" in err
    assert f"wrote 11 rows to {out}" in err


async def test_the_stop_file_ends_a_capture_that_receives_nothing(tmp_path, monkeypatch, capsys):
    stop_file = tmp_path / ".stop"
    drive = Drive(ctx=new_context())
    drive.run(50)
    drive.do(lambda: stop_file.write_text("stop", encoding="utf-8"))
    FakeLive.install(monkeypatch, drive.steps, drive.ctx, hang=True)
    out = tmp_path / "stint.csv"

    assert await _cmd_capture(capture_args(out, stop_file=stop_file)) == 0

    assert len(data_rows(out)) == 10
    err = capsys.readouterr().err
    assert f"stop-file detected: {stop_file}" in err


async def test_a_second_stop_request_does_not_cut_the_closing_of_the_files(
    tmp_path, monkeypatch, capsys
):
    """Stop pressed twice: the second cancellation arrives while files are closed."""
    from lfs_telemetry.capture import CaptureSession

    received = asyncio.Event()
    drive = Drive(ctx=new_context())
    drive.run(100 + 1000 + 100)
    drive.do(received.set)  # every sample was taken; LFS goes silent
    FakeLive.install(monkeypatch, drive.steps, drive.ctx, hang=True)
    slow_finish = CaptureSession.finish
    closing = asyncio.Event()
    loop = asyncio.get_running_loop()

    def finish(self) -> None:
        loop.call_soon_threadsafe(closing.set)
        time.sleep(0.2)  # a slow disk
        slow_finish(self)

    monkeypatch.setattr(CaptureSession, "finish", finish)
    out = tmp_path / "stint.csv"
    task = asyncio.ensure_future(_cmd_capture(capture_args(out, per_lap=True)))
    await asyncio.wait_for(received.wait(), 10)
    await asyncio.sleep(0.05)

    task.cancel()  # Stop
    await asyncio.wait_for(closing.wait(), 5)
    task.cancel()  # Stop again, while the files are being closed

    assert await asyncio.wait_for(task, 10) == 0
    assert len(data_rows(out)) == 240
    assert len(list(tmp_path.glob("*_lap01.csv"))) == 1


async def test_a_lap_limit_also_ends_an_overlay_only_capture(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=new_context())
    drive.run(100 + 5000)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    live_file = tmp_path / "live.json"

    args = capture_args(tmp_path / "stint.csv", no_csv=True, laps=2, live_file=live_file)
    assert await _cmd_capture(args) == 0

    err = capsys.readouterr().err
    assert "[capture] flying lap 2/2 complete (20.000s)" in err
    assert "flying lap 3" not in err
    assert list(tmp_path.glob("*.csv")) == []


async def test_the_time_limit_ends_the_capture(tmp_path, monkeypatch):
    drive = Drive(ctx=new_context())
    drive.run(50)
    drive.do(lambda: time.sleep(0.08))
    drive.run(500)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    assert await _cmd_capture(capture_args(out, seconds=0.05)) == 0

    assert len(data_rows(out)) == 11


async def test_an_error_of_the_listener_still_writes_what_was_captured(
    tmp_path, monkeypatch, capsys
):
    drive = Drive(ctx=new_context())
    drive.run(50)
    drive.steps.append(OSError("socket gone"))
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    assert await _cmd_capture(capture_args(out)) == 0

    assert len(data_rows(out)) == 10
    assert "aborted: OSError: socket gone" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# The recording gate
# ---------------------------------------------------------------------------


async def test_waiting_on_track_drops_the_samples_before_the_car_moves(
    tmp_path, monkeypatch, capsys
):
    drive = Drive(ctx=new_context())
    drive.wait(15)
    drive.run(100)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"

    await _cmd_capture(capture_args(out, wait_on_track=True))

    assert len(data_rows(out)) == 20
    assert "[capture] armed: car moving (180.0 km/h)" in capsys.readouterr().err


async def test_overlay_only_mode_writes_no_csv(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=new_context())
    drive.run(1200)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    out = tmp_path / "stint.csv"
    live_file = tmp_path / "live.json"

    args = capture_args(out, no_csv=True, per_lap=True, live_file=live_file)
    assert await _cmd_capture(args) == 0

    assert list(tmp_path.glob("*.csv")) == []
    assert "overlay-only mode: no CSV written." in capsys.readouterr().err
    assert json.loads(live_file.read_text(encoding="utf-8"))["view_plid"] == 1


# ---------------------------------------------------------------------------
# The live snapshot
# ---------------------------------------------------------------------------


async def test_the_live_file_follows_the_lap_in_progress(tmp_path, monkeypatch):
    ctx = new_context()
    drive = Drive(ctx=ctx, start_m=0.0)
    drive.packets(is_mci(1, 2))
    drive.run(1000, lap_packet_lag=0)  # a whole lap: 20.000 s, IS_LAP on the line
    drive.packets(is_spx(1, 1, 7000))
    drive.run(500)
    drive.do(lambda: time.sleep(0.12))  # the file is refreshed ten times a second
    drive.run(50)
    FakeLive.install(monkeypatch, drive.steps, ctx)
    live_file = tmp_path / "live.json"

    await _cmd_capture(capture_args(tmp_path / "stint.csv", live_file=live_file))

    snap = json.loads(live_file.read_text(encoding="utf-8"))
    assert snap["armed"] is True
    assert snap["track"] == "BL1"
    assert snap["view_plid"] == 1
    assert snap["view_lap"] == 1
    assert snap["last_lap_ms"] == snap["best_lap_ms"] == 20_000
    # 100 samples after the line of the lap in progress: 10.0 s on LFS's clock.
    assert snap["current_lap_ms"] == 10_000
    assert snap["view_speed_kmh"] == 180.0
    assert snap["view_gear"] == 3
    assert snap["view_fuel_pct"] == 50.0
    assert [tyre["corner"] for tyre in snap["tyres"]] == ["RL", "RR", "FL", "FR"]
    assert len(snap["standings"]) == 2
    assert snap["traffic"]["num_cars"] == 2
    assert {car["plid"] for car in snap["cars"]} == {1, 2}


# ---------------------------------------------------------------------------
# Diagnostics
# ---------------------------------------------------------------------------


async def test_debug_insim_reports_each_lap_packet(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=new_context())
    drive.run(200)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)

    await _cmd_capture(capture_args(tmp_path / "stint.csv", debug_insim=True))

    assert "[debug] IS_LAP plid=1 laps=1 last=2000ms" in capsys.readouterr().err


async def test_progress_is_reported_every_200_samples(tmp_path, monkeypatch, capsys):
    drive = Drive(ctx=new_context())
    drive.run(1100)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)

    await _cmd_capture(capture_args(tmp_path / "stint.csv"))

    err = capsys.readouterr().err
    assert "[capture] 200 samples\n" in err
    assert "[capture] tracking PLID 1 (via view_plid, lap_count=0)" in err
