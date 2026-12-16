"""Each sample carries the race state of its own moment (ERR-17).

Every sample used to refer to the one mutable ``RaceContext``, and the
``ctx_*`` columns were read from it when the file was written: every row
of a file carried the state at the end.
"""

from __future__ import annotations

import asyncio
import dataclasses
from types import SimpleNamespace

import pytest

from lfs_telemetry.telemetry.live import (
    ContextSnapshot,
    LiveTelemetry,
    TelemetrySample,
    snapshot_context,
)
from lfs_telemetry.telemetry.protocol.packets import InSimObjectHit
from lfs_telemetry.telemetry.replay import write_csv_replay
from tests._capture_sim import column, feed, is_pit, is_spx, make_sample, new_context
from tests._fake_insim import FakeInSim, is_lap, is_npl, is_rst, is_sta, until
from tests._wire import TINY
from tests.test_live_udp import outgauge_pack, outsim_pack2, send_udp


def _object_hit(plid: int) -> InSimObjectHit:
    return InSimObjectHit(
        player_id=plid,
        closing_speed_ms=3.0,
        time_ms=0,
        contact_direction_rad=0.0,
        contact_heading_rad=0.0,
        contact_speed_ms=10,
        contact_x_m=0.0,
        contact_y_m=0.0,
        map_x_m=0.0,
        map_y_m=0.0,
        map_z_m=0.0,
        object_index=0,
        flags=0,
    )


async def _emit(live: LiveTelemetry, time_ms: int) -> TelemetrySample:
    """Pass a sample through the listener, as a fused pair of datagrams would."""
    await live._emit(make_sample(time_ms))
    sample = live._queue.get_nowait()
    assert sample is not None
    return sample


def _listener(ctx) -> LiveTelemetry:
    live = LiveTelemetry(outsim_port=0, outgauge_port=0)
    live._insim = SimpleNamespace(context=ctx)  # type: ignore[assignment]
    return live


async def test_rows_written_later_keep_the_context_of_their_sample(tmp_path):
    ctx = new_context(plid=1)
    live = _listener(ctx)

    first = await _emit(live, 1000)
    feed(ctx, is_spx(1, 1, 30_000), is_lap(1, ltime=91_234))
    second = await _emit(live, 1010)
    feed(ctx, is_pit(1), is_lap(1, ltime=88_000))
    third = await _emit(live, 1020)

    # Written at the end, when the context holds the state after lap 2.
    path = tmp_path / "laps.csv"
    write_csv_replay(path, [first, second, third])

    assert column(path, "ctx_view_lap_count") == ["0", "1", "2"]
    assert column(path, "ctx_view_last_lap_ms") == ["", "91234", "88000"]
    assert column(path, "ctx_view_last_split1_ms") == ["", "30000", "30000"]
    assert column(path, "ctx_pit_stop_count") == ["0", "0", "1"]
    assert column(path, "ctx_track") == ["BL1"] * 3


async def test_the_snapshot_is_renewed_only_when_the_context_changes():
    ctx = new_context(plid=1)
    live = _listener(ctx)

    a = await _emit(live, 1000)
    b = await _emit(live, 1010)
    feed(ctx, is_lap(1, ltime=90_000))
    c = await _emit(live, 1020)
    d = await _emit(live, 1030)

    assert a.context is b.context
    assert c.context is not b.context
    assert c.context is d.context
    assert a.race_context is d.race_context is ctx  # the live object, as before
    with pytest.raises(dataclasses.FrozenInstanceError):
        a.context.view_lap_count = 5  # type: ignore[misc]


async def test_only_the_events_of_the_viewed_car_are_counted():
    ctx = new_context(plid=1)
    feed(ctx, is_npl(2))
    live = _listener(ctx)

    feed(ctx, is_pit(2))
    ctx.update(_object_hit(2))
    other_cars = await _emit(live, 1000)
    feed(ctx, is_pit(1))
    ctx.update(_object_hit(1))
    ctx.update(_object_hit(1))
    own = await _emit(live, 1010)

    assert (other_cars.context.view_pit_stop_count, other_cars.context.view_obh_count) == (0, 0)
    assert (own.context.view_pit_stop_count, own.context.view_obh_count) == (1, 2)


async def test_the_counts_follow_the_view_and_a_restart():
    ctx = new_context(plid=1)
    feed(ctx, is_npl(2), is_pit(2), is_pit(2), is_pit(1))
    live = _listener(ctx)

    assert (await _emit(live, 1000)).context.view_pit_stop_count == 1
    feed(ctx, is_sta(view_plid=2))
    assert (await _emit(live, 1010)).context.view_pit_stop_count == 2
    feed(ctx, is_rst())  # a race start empties the logs
    restarted = (await _emit(live, 1020)).context
    assert restarted.view_pit_stop_count == 0
    assert restarted.session_generation == 1


async def test_a_capture_without_insim_has_no_context():
    live = LiveTelemetry(outsim_port=0, outgauge_port=0)

    sample = await _emit(live, 1000)

    assert sample.context is None and sample.recorded_context is None


def test_a_sample_built_by_hand_is_recorded_with_its_context_as_it_is(tmp_path):
    ctx = new_context(plid=1)
    feed(ctx, is_lap(1, ltime=70_000))
    sample = make_sample(1000, ctx=ctx)

    assert sample.context is None
    assert sample.recorded_context == snapshot_context(ctx)
    path = tmp_path / "one.csv"
    write_csv_replay(path, [sample])
    assert column(path, "ctx_view_last_lap_ms") == ["70000"]


def test_the_snapshot_of_an_empty_context():
    from lfs_telemetry.telemetry.protocol.insim import RaceContext

    assert snapshot_context(RaceContext()) == ContextSnapshot()
    assert ContextSnapshot().view_last_hlv_name is None


async def test_over_the_wire_each_sample_has_the_lap_count_of_its_moment():
    """A fake LFS: InSim over TCP, OutSim and OutGauge over UDP."""
    answers = {
        TINY["TINY_SST"]: lambda req_i: [is_sta(req_i=req_i, view_plid=1)],
        TINY["TINY_NPL"]: lambda req_i: [is_npl(1, req_i=req_i)],
    }
    async with (
        FakeInSim(on_tiny=answers) as lfs,
        LiveTelemetry(
            outsim_port=0, outgauge_port=0, insim_host="127.0.0.1", insim_port=lfs.port
        ) as live,
    ):
        conn = await lfs.connection(0)
        ctx = live.race_context
        assert ctx is not None
        await until(lambda: ctx.view_player_id == 1 and 1 in ctx.players)
        samples = live.samples()

        send_udp(live.outsim_port, outsim_pack2(5000))
        send_udp(live.outgauge_port, outgauge_pack(5000))
        before = await asyncio.wait_for(anext(samples), 5.0)
        await conn.send(is_lap(1, ltime=95_000))
        await until(lambda: ctx.lap_count.get(1) == 1)
        send_udp(live.outsim_port, outsim_pack2(5010))
        send_udp(live.outgauge_port, outgauge_pack(5010))
        after = await asyncio.wait_for(anext(samples), 5.0)

    assert before.context is not None and after.context is not None
    assert (before.context.view_lap_count, before.context.view_last_lap_ms) == (0, None)
    assert (after.context.view_lap_count, after.context.view_last_lap_ms) == (1, 95_000)
    assert before.context.view_car == "XFG"
