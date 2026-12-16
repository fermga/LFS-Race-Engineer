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
    is_tiny,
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


async def test_a_connection_that_falls_silent_is_taken_for_dead(monkeypatch, caplog):
    """No FIN ever arrives from an LFS machine that dropped off the network."""
    monkeypatch.setattr(insim, "_SILENCE_TIMEOUT_S", 0.1)
    async with FakeInSim() as lfs:  # answers the handshake, then never speaks
        client = quick_client(lfs)
        with caplog.at_level("WARNING", logger=insim.__name__):
            await client.start()
            try:
                first = await lfs.connection(0)
                await lfs.connection(1)  # the client gave the first one up and came back
                await asyncio.wait_for(first.closed.wait(), 5.0)
            finally:
                await client.stop()
    lost = [r.getMessage() for r in caplog.records if "connection to LFS lost" in r.getMessage()]
    assert "nothing received for 0.1 s" in lost[0]


async def test_a_timeout_of_the_network_stack_is_reported_as_such(monkeypatch, caplog):
    """ETIMEDOUT from the socket is not the silence watchdog: say what it was."""
    real_read = insim._read_packet
    failed = False

    async def read_then_time_out(reader):
        nonlocal failed
        if failed:
            return await real_read(reader)
        failed = True
        raise TimeoutError(10060, "the connected party did not respond")

    async with FakeInSim() as lfs:
        client = quick_client(lfs)
        await client.start()
        try:
            first = await lfs.connection(0)
            monkeypatch.setattr(insim, "_read_packet", read_then_time_out)
            with caplog.at_level("WARNING", logger=insim.__name__):
                await first.send(is_tiny(TINY["TINY_NONE"]))  # ends the read in progress
                await lfs.connection(1)
        finally:
            await client.stop()
    lost = [r.getMessage() for r in caplog.records if "connection to LFS lost" in r.getMessage()]
    assert "did not respond" in lost[0]
    assert "nothing received" not in lost[0]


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


# ---------------------------------------------------------------------------
# Edge cases of the supervisor
# ---------------------------------------------------------------------------


async def test_stop_right_after_the_connection_dropped_does_not_hang(monkeypatch):
    """A stop() that lands while the lost connection is being wound down.

    The supervisor used to wait for its helper task under a blanket
    ``suppress``, which swallowed the cancellation sent by stop(): it went on
    to reconnect and stop() waited for it for ever.
    """

    async def slow_to_wind_down(self, writer):
        try:
            await asyncio.sleep(3600)
        except asyncio.CancelledError:
            await asyncio.sleep(0.2)  # still on its way out when stop() arrives
            raise

    monkeypatch.setattr(InSimClient, "_state_refresh_loop", slow_to_wind_down)
    async with FakeInSim() as lfs:
        client = quick_client(lfs)
        await client.start()
        first = await lfs.connection(0)
        await first.close()
        await asyncio.sleep(0.05)  # the read loop has seen the end of the stream

        await asyncio.wait_for(client.stop(), 2.0)

        await asyncio.wait_for(client.wait_closed(), 1.0)
        await asyncio.sleep(0.2)
        assert len(lfs.connections) == 1  # and it did not reconnect behind our back


def _announced_delays(caplog) -> list[float]:
    lost = [r.getMessage() for r in caplog.records if "connection to LFS lost" in r.getMessage()]
    return [float(re.search(r" in ([\d.]+) s$", message).group(1)) for message in lost]


async def test_a_connection_that_keeps_dropping_is_retried_ever_more_slowly(caplog):
    """LFS answers IS_ISI and hangs up, every time: no storm of connections."""
    answer = lambda req_i: [is_ver(req_i=req_i), "close"]  # noqa: E731
    async with FakeInSim(answer_isi=answer) as lfs:
        client = quick_client(lfs, reconnect_initial_delay_s=0.02, reconnect_max_delay_s=0.16)
        with caplog.at_level("WARNING", logger=insim.__name__):
            await client.start()  # the handshake itself succeeds
            try:
                await until(lambda: len(_announced_delays(caplog)) >= 5)
            finally:
                await client.stop()

    # Each reconnection succeeded, yet the wait before the next one grew.
    assert _announced_delays(caplog)[:5] == [0.02, 0.04, 0.08, 0.16, 0.16]
    lost = [r.getMessage() for r in caplog.records if "connection to LFS lost" in r.getMessage()]
    assert "right after the handshake: wrong admin password?" in lost[0]


async def test_a_hang_up_noticed_while_writing_gets_the_same_diagnosis(monkeypatch, caplog):
    """A close is not always seen as the end of the stream: on Linux it usually
    surfaces as EPIPE on the next write. The diagnosis must not depend on that."""

    async def hang_up_seen_by_a_write(self, reader, writer):
        raise BrokenPipeError(32, "Broken pipe")

    monkeypatch.setattr(InSimClient, "_read_loop", hang_up_seen_by_a_write)
    async with FakeInSim() as lfs:
        client = quick_client(lfs, reconnect_initial_delay_s=0.02, reconnect_max_delay_s=0.16)
        with caplog.at_level("WARNING", logger=insim.__name__):
            await client.start()
            try:
                await until(lambda: len(_announced_delays(caplog)) >= 2)
            finally:
                await client.stop()

    assert _announced_delays(caplog)[:2] == [0.02, 0.04]
    lost = [r.getMessage() for r in caplog.records if "connection to LFS lost" in r.getMessage()]
    assert (
        "(LFS closed the connection (BrokenPipeError) right after the handshake: "
        "wrong admin password?)" in lost[0]
    )


async def test_a_connection_that_proved_stable_restarts_the_delay(monkeypatch, caplog):
    monkeypatch.setattr(insim, "_STABLE_CONNECTION_S", 0.0)  # every connection counts as stable
    answer = lambda req_i: [is_ver(req_i=req_i), "close"]  # noqa: E731
    async with FakeInSim(answer_isi=answer) as lfs:
        client = quick_client(lfs, reconnect_initial_delay_s=0.02, reconnect_max_delay_s=0.16)
        with caplog.at_level("WARNING", logger=insim.__name__):
            await client.start()
            try:
                await until(lambda: len(_announced_delays(caplog)) >= 4)
            finally:
                await client.stop()
    assert _announced_delays(caplog)[:4] == [0.02, 0.02, 0.02, 0.02]


async def _listen(client: InSimClient, seen: list) -> None:
    async for event in client.events():
        seen.append(event)


async def test_events_end_when_the_client_is_stopped():
    async with FakeInSim() as lfs:
        client = quick_client(lfs)
        await client.start()
        conn = await lfs.connection(0)
        seen: list = []
        listener = asyncio.ensure_future(_listen(client, seen))
        await asyncio.sleep(0)
        await conn.send(is_npl(3))
        await until(lambda: len(seen) == 1)

        await client.stop()

        await asyncio.wait_for(listener, 2.0)  # the "async for" ended by itself
        assert [event async for event in client.events()] == []  # and stays ended


async def test_events_survive_a_reconnection_and_end_without_one():
    async with FakeInSim() as lfs:
        client = quick_client(lfs)
        await client.start()
        seen: list = []
        listener = asyncio.ensure_future(_listen(client, seen))
        await asyncio.sleep(0)
        first = await lfs.connection(0)
        await first.close()
        second = await lfs.connection(1)
        await until(lambda: client.context.connected)
        await second.send(is_npl(4))
        await until(lambda: len(seen) == 1)  # still listening on the new connection
        assert not listener.done()

        client.reconnect = False
        await second.close()
        await asyncio.wait_for(listener, 5.0)  # no connection, none to come: the end
        await client.stop()


async def test_events_raise_the_error_that_ended_the_client():
    versions = iter([10, 9])

    def answer(req_i: int) -> list[bytes]:
        return [is_ver(req_i=req_i, insim_ver=next(versions))]

    async with FakeInSim(answer_isi=answer) as lfs:
        client = quick_client(lfs)
        await client.start()
        listener = asyncio.ensure_future(_listen(client, []))
        await asyncio.sleep(0)
        first = await lfs.connection(0)
        await first.close()

        with pytest.raises(InSimVersionError, match="InSim 9"):
            await asyncio.wait_for(listener, 5.0)
        await client.stop()
