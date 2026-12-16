"""The InSim client survives LFS going away (ERR-45).

A scripted fake LFS (tests/_fake_insim.py) accepts the client, sends a few
packets and drops the connection, the way LFS does when it exits, on
``/insim=0`` or when it leaves a host.
"""

from __future__ import annotations

import asyncio
import re

import pytest

from lfs_telemetry.telemetry.protocol import insim
from lfs_telemetry.telemetry.protocol.insim import InSimClient, InSimVersionError
from tests._fake_insim import (
    FakeInSim,
    is_lap,
    is_mci,
    is_npl,
    is_sta,
    is_ver,
    until,
)
from tests._wire import ISP, TINY

STATE_REQUESTS = {TINY["TINY_SST"], TINY["TINY_NCN"], TINY["TINY_NPL"], TINY["TINY_RST"]}


def quick_client(lfs: FakeInSim, **options) -> InSimClient:
    """A client that retries within milliseconds instead of seconds.

    The short connection timeout matters on Windows, where a connection to
    a closed local port takes about two seconds to be refused.
    """
    settings = {
        "reconnect_initial_delay_s": 0.01,
        "reconnect_max_delay_s": 0.04,
        "connect_timeout_s": 0.2,
    }
    settings.update(options)
    return InSimClient("127.0.0.1", lfs.port, **settings)


async def test_the_client_reconnects_after_lfs_closes_and_the_context_is_reset():
    async with FakeInSim() as lfs:
        client = quick_client(lfs)
        await client.start()
        try:
            ctx = client.context
            first = await lfs.connection(0)
            await first.send(
                is_sta(track=b"BL1", view_plid=1),
                is_npl(1),
                is_lap(1, ltime=91_000),
                is_mci(1, 2),
            )
            await until(lambda: ctx.lap_count.get(1) == 1 and ctx.last_mci is not None)
            assert ctx.connected is True
            generation = ctx.session_generation

            await first.close()  # LFS closes the connection

            # The client comes back by itself ...
            second = await lfs.connection(1)
            await until(lambda: ctx.connected and ctx.session_generation != generation)
            # ... goes through the whole handshake again and asks for the state,
            assert second.isi is not None
            assert second.isi[1] == ISP["ISP_ISI"] and second.isi[2] != 0
            await until(lambda: len(second.tiny_requests()) >= 4)
            assert {sub_t for sub_t, _ in second.tiny_requests()[:4]} == STATE_REQUESTS
            # ... and the context, the same object, starts again from nothing.
            assert client.context is ctx
            assert ctx.session_generation == generation + 1
            assert ctx.lap_count == {}
            assert ctx.lap_times_ms == {}
            assert ctx.players == {}
            assert ctx.last_mci is None
            assert (ctx.track, ctx.view_player_id) == (None, None)
            assert ctx.lfs_version == "0.8B"  # from the IS_VER of the new connection

            # It is live again: packets on the new connection are taken in.
            await second.send(is_sta(track=b"AS1", view_plid=5), is_npl(5))
            await until(lambda: ctx.track == "AS1" and 5 in ctx.players)
            assert client.failure is None
        finally:
            await client.stop()
        assert ctx.connected is False


async def test_while_lfs_is_away_the_context_says_so_and_the_attempts_back_off(caplog):
    def failed_attempts() -> list[str]:
        return [r.getMessage() for r in caplog.records if "reconnect attempt" in r.getMessage()]

    async with FakeInSim() as lfs:
        client = quick_client(lfs, reconnect_initial_delay_s=0.02, reconnect_max_delay_s=0.08)
        await client.start()
        try:
            ctx = client.context
            first = await lfs.connection(0)
            await first.send(is_npl(1), is_lap(1, ltime=91_000), is_mci(1, 2))
            await until(lambda: ctx.last_mci is not None and ctx.lap_count.get(1) == 1)

            with caplog.at_level("WARNING", logger=insim.__name__):
                await lfs.pause()  # LFS exits: the connection drops, the port is closed
                await until(lambda: not ctx.connected)
                # Stale, and it says so. No ghost cars are left on the radar ...
                assert ctx.last_mci is None
                assert ctx.snapshot()["insim_connected"] is False
                # ... while what was learnt can still be read (a last lap to flush).
                assert ctx.lap_times_ms == {1: [91_000]}
                assert client.failure is None

                await until(lambda: len(failed_attempts()) >= 4)
                generation = ctx.session_generation
                await lfs.resume()  # LFS is back
                await until(lambda: ctx.connected)

            messages = [r.getMessage() for r in caplog.records]
            assert any("connection to LFS lost" in m for m in messages)
            # Every attempt is logged, numbered, with the delay before the next:
            attempts = failed_attempts()
            numbers = [int(re.search(r"attempt (\d+)", m).group(1)) for m in attempts]
            assert numbers == list(range(1, len(numbers) + 1))
            delays = [float(re.search(r"next attempt in ([\d.]+) s", m).group(1)) for m in attempts]
            # ... doubling from the initial 0.02 s and capped at 0.08 s.
            assert delays[:3] == [0.04, 0.08, 0.08]
            assert max(delays) == 0.08
            assert any("reconnected to LFS" in m for m in messages)
            assert ctx.session_generation == generation + 1
            assert ctx.lap_times_ms == {}
        finally:
            await client.stop()


async def test_an_lfs_that_returns_with_another_insim_version_ends_the_client():
    versions = iter([10, 9])

    def answer(req_i: int) -> list[bytes]:
        return [is_ver(req_i=req_i, insim_ver=next(versions))]

    async with FakeInSim(answer_isi=answer) as lfs:
        client = quick_client(lfs)
        await client.start()
        first = await lfs.connection(0)
        await first.close()

        with pytest.raises(InSimVersionError, match="InSim 9"):
            await asyncio.wait_for(client.wait_closed(), 5.0)

        assert isinstance(client.failure, InSimVersionError)
        assert client.context.connected is False
        await client.stop()


async def test_without_reconnect_the_client_stops_and_the_context_says_so():
    async with FakeInSim() as lfs:
        client = InSimClient("127.0.0.1", lfs.port, reconnect=False)
        await client.start()
        first = await lfs.connection(0)
        await first.close()

        await asyncio.wait_for(client.wait_closed(), 5.0)  # returns; nothing to raise

        assert client.context.connected is False
        assert client.failure is None
        assert len(lfs.connections) == 1
        await client.stop()


async def test_a_connection_that_falls_silent_is_taken_for_dead(monkeypatch):
    """No FIN ever arrives from an LFS machine that dropped off the network."""
    monkeypatch.setattr(insim, "_SILENCE_TIMEOUT_S", 0.1)
    async with FakeInSim() as lfs:  # answers the handshake, then never speaks
        client = quick_client(lfs)
        await client.start()
        try:
            first = await lfs.connection(0)
            await lfs.connection(1)  # the client gave the first one up and came back
            await asyncio.wait_for(first.closed.wait(), 5.0)
        finally:
            await client.stop()


async def test_a_stream_out_of_step_is_dropped_and_replaced():
    async with FakeInSim() as lfs:
        client = quick_client(lfs)
        await client.start()
        try:
            first = await lfs.connection(0)
            await first.send(bytes(4))  # a "packet" whose Size byte is 0
            await lfs.connection(1)
            await asyncio.wait_for(first.closed.wait(), 5.0)
        finally:
            await client.stop()


async def test_stop_while_waiting_to_reconnect_returns_at_once():
    async with FakeInSim() as lfs:
        client = quick_client(lfs, reconnect_initial_delay_s=30.0, reconnect_max_delay_s=30.0)
        await client.start()
        await lfs.pause()
        await until(lambda: not client.context.connected)

        await asyncio.wait_for(client.stop(), 2.0)

        assert client.failure is None
        await asyncio.wait_for(client.wait_closed(), 2.0)
