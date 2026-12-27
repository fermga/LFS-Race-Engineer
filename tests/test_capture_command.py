"""The ``capture`` command end to end, against a scripted LFS (no network).

The scripts come from :mod:`tests._capture_sim`: a car driving round a
1000 m track at 50 m/s, ten samples per second, with the InSim packets LFS
sends on the way.
"""

from __future__ import annotations

import asyncio
import json
import math
import time

import pytest

from lfs_telemetry.cli import _state
from lfs_telemetry.cli.capture import _cmd_capture
from lfs_telemetry.telemetry.protocol.packets import (
    FLG_BLUE,
    FLG_YELLOW,
    PITLANE_ENTER,
    PITLANE_EXIT,
    InSimFlag,
    InSimPitLane,
)
from tests._capture_sim import (
    Drive,
    FakeLive,
    capture_args,
    data_rows,
    feed,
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


async def test_options_that_cannot_be_used_start_nothing(tmp_path, monkeypatch, capsys):
    """Also for a program that builds the options itself (the command line refuses first)."""
    live = FakeLive.install(monkeypatch, [], None)
    args = capture_args(tmp_path / "stint.csv", laps=2, insim_host=None, outsim_opts=0)

    assert await _cmd_capture(args) == 2

    assert "--laps needs to know where a lap ends" in capsys.readouterr().err
    assert live.created == [] and list(tmp_path.iterdir()) == []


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
        # Crew Chief on its usual port and a dashboard on another machine.
        forward_outsim=[("127.0.0.1", 30000), ("10.0.0.2", 31000)],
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
        "forward_outsim": [("127.0.0.1", 30000), ("10.0.0.2", 31000)],
        "forward_outgauge": (),  # not asked for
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


async def test_the_stop_file_ends_a_capture_that_still_waits_for_lfs(tmp_path, monkeypatch, capsys):
    """ERR-43: the stop file was only looked at once InSim had connected."""
    stop_file = tmp_path / ".stop"

    class NoLfs(FakeLive):
        async def __aenter__(self):
            await asyncio.Event().wait()  # LFS is not running: the connection never comes

    live = NoLfs.install(monkeypatch, [], None)
    task = asyncio.ensure_future(
        _cmd_capture(capture_args(tmp_path / "stint.csv", stop_file=stop_file, wait_on_track=True))
    )
    await asyncio.sleep(0.1)
    assert not task.done()

    stop_file.write_text("stop", encoding="utf-8")

    assert await asyncio.wait_for(task, 3) == 0
    err = capsys.readouterr().err
    assert f"stop-file detected: {stop_file}" in err
    assert "stopped by user" in err
    assert len(live.created) == 1


async def test_a_stop_asked_of_an_earlier_capture_does_not_stop_the_next(tmp_path, monkeypatch):
    drive = Drive(ctx=new_context())
    drive.run(100)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    _state.STOP_REQUESTED = True  # left behind by a capture that ran before in this process
    out = tmp_path / "stint.csv"

    assert await _cmd_capture(capture_args(out)) == 0

    assert len(data_rows(out)) == 20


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

    # What was captured is written, and the exit code says it went wrong
    # (it used to be 0: nobody could tell a failed capture from a good one).
    assert await _cmd_capture(capture_args(out)) == 1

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

    args = capture_args(out, no_csv=True, live_file=live_file)
    assert await _cmd_capture(args) == 0

    assert list(tmp_path.glob("*.csv")) == []
    assert "overlay-only mode: no CSV written." in capsys.readouterr().err
    assert json.loads(live_file.read_text(encoding="utf-8"))["capture_ended"] is True


# ---------------------------------------------------------------------------
# The live snapshot
# ---------------------------------------------------------------------------


def _published(monkeypatch, ready: asyncio.Event | None = None) -> list[dict]:
    """Every snapshot the command writes from now on, in order."""
    from lfs_telemetry.telemetry import live_publisher

    snapshots: list[dict] = []
    write = live_publisher.write_snapshot_atomic

    def recording(path, snap):
        snapshots.append(snap)
        write(path, snap)
        if ready is not None:
            ready.set()

    monkeypatch.setattr(live_publisher, "write_snapshot_atomic", recording)
    return snapshots


async def test_warnings_do_not_wait_for_the_next_snapshot_or_udp(tmp_path, monkeypatch):
    from lfs_telemetry.cli import capture

    ctx = new_context()
    feed(ctx, is_mci(1, 2))
    FakeLive.install(monkeypatch, [], ctx, hang=True)
    ready = asyncio.Event()
    snapshots = _published(monkeypatch, ready)
    stop_file = tmp_path / ".stop"
    # Make the next periodic tick unreachable within this test.
    monkeypatch.setattr(capture, "PUBLISH_INTERVAL_S", 60)
    task = asyncio.create_task(
        _cmd_capture(
            capture_args(
                tmp_path / "stint.csv", live_file=tmp_path / "live.json", stop_file=stop_file
            )
        )
    )

    async def next_frame():
        await asyncio.wait_for(ready.wait(), 2)
        ready.clear()
        return snapshots[-1]

    try:
        await next_frame()
        ctx.update(InSimFlag(2, 1, FLG_BLUE, 1))
        ctx.update(InSimPitLane(2, PITLANE_ENTER))
        assert not ctx.alert_changed.is_set()
        for event, blue, yellow, pits in (
            (InSimFlag(1, 1, FLG_BLUE, 2), True, False, False),
            (InSimFlag(1, 1, FLG_YELLOW, 0), True, True, False),
            (InSimFlag(1, 0, FLG_BLUE, 2), False, True, False),
            (InSimFlag(1, 0, FLG_YELLOW, 0), False, False, False),
            (InSimPitLane(1, PITLANE_ENTER), False, False, True),
            (InSimPitLane(1, PITLANE_EXIT), False, False, False),
        ):
            ctx.update(event)
            frame = await next_frame()
            assert frame["traffic"]["blue_flag"] is blue
            assert frame["traffic"]["yellow_flag"] is yellow
            assert next(row for row in frame["standings"] if row["view"])["in_pit"] is pits
            ctx.update(event)
            assert not ctx.alert_changed.is_set()
    finally:
        stop_file.write_text("stop", encoding="utf-8")
        await asyncio.wait_for(task, 10)


def test_a_snapshot_is_written_just_after_the_places_of_the_cars_have_come():
    """InSim gives them on a clock of its own: written on ours they are up to 0.1 s old."""
    from lfs_telemetry.cli.capture import JUST_AFTER_S, PUBLISH_INTERVAL_S, _next_snapshot

    assert _next_snapshot(5.0, 5.001, None) == pytest.approx(5.1)  # without InSim, evenly

    now, due, ages = 50.0, 50.0, []
    for _ in range(50):
        due = _next_snapshot(due, now, 50.0 - 0.067 + 0.1 * math.floor((now - 49.933) / 0.1))
        now = due + 0.001
        ages.append((now - 49.933) % 0.1)
    assert ages[-1] == pytest.approx(JUST_AFTER_S + 0.001, abs=1e-6)
    assert max(ages[2:]) - min(ages[2:]) < 1e-6  # from then on, at the same moment of each

    # Cars that stopped coming long ago, or a clock that is ahead: evenly again.
    for cars_at in (now - 5.0, now + 5.0):
        assert _next_snapshot(now, now, cars_at) == pytest.approx(now + PUBLISH_INTERVAL_S)


async def test_snapshots_are_published_on_a_timer_while_nothing_is_received(tmp_path, monkeypatch):
    """ERR-53: a connected capture with no samples keeps the live file changing."""
    ctx = new_context()
    feed(ctx, is_mci(1, 2))
    FakeLive.install(monkeypatch, [], ctx, hang=True)  # connected, and LFS sends nothing
    snapshots = _published(monkeypatch)
    live_file = tmp_path / "live.json"
    stop_file = tmp_path / ".stop"

    task = asyncio.ensure_future(
        _cmd_capture(capture_args(tmp_path / "stint.csv", live_file=live_file, stop_file=stop_file))
    )
    await asyncio.sleep(0.65)
    stop_file.write_text("stop", encoding="utf-8")
    assert await asyncio.wait_for(task, 10) == 0

    live = [snap for snap in snapshots if not snap["capture_ended"]]
    # Ten a second: 0.65 s give six or seven, less what a busy machine drops.
    assert 3 <= len(live) <= 10
    assert len({snap["ts"] for snap in live}) == len(live), "each one differs: the heartbeat"
    assert all(snap["insim_connected"] and len(snap["standings"]) == 2 for snap in live)
    assert all(snap["samples"] == 0 and snap["view_rpm"] is None for snap in live)
    # The last word is that the capture ended, and it is what stays on disk.
    assert [snap["capture_ended"] for snap in snapshots[-2:]] == [False, True]
    assert json.loads(live_file.read_text(encoding="utf-8"))["capture_ended"] is True


async def test_the_snapshot_of_an_earlier_capture_is_gone_before_lfs_is_there(
    tmp_path, monkeypatch
):
    """Overlay-only captures reuse one file: it showed the session before."""
    live_file = tmp_path / "live.json"
    live_file.write_text('{"view_rpm": 7000, "view_gear": 5}', encoding="utf-8")
    seen: list[dict] = []

    class Waiting(FakeLive):
        async def __aenter__(self):
            # LFS is not running: this is where the capture waits for it.
            await asyncio.sleep(0.25)
            seen.append(json.loads(live_file.read_text(encoding="utf-8")))
            return await super().__aenter__()

    Waiting.install(monkeypatch, [], None)

    await _cmd_capture(capture_args(tmp_path / "stint.csv", live_file=live_file, no_csv=True))

    (while_waiting,) = seen
    assert while_waiting["view_rpm"] is None and while_waiting["view_gear"] is None
    assert while_waiting["capture_ended"] is False and while_waiting["armed"] is True


async def test_without_a_live_file_no_snapshot_is_written(tmp_path, monkeypatch):
    drive = Drive(ctx=new_context())
    drive.run(100)
    FakeLive.install(monkeypatch, drive.steps, drive.ctx)
    snapshots = _published(monkeypatch)

    assert await _cmd_capture(capture_args(tmp_path / "stint.csv")) == 0

    assert snapshots == []
    assert sorted(path.name for path in tmp_path.iterdir()) == ["stint.csv"]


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
