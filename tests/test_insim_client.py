"""InSimClient against a scripted fake LFS: handshake, state, shutdown (ERR-30)."""

from __future__ import annotations

import asyncio
import logging
import socket

import pytest

from lfs_telemetry.telemetry.protocol import insim
from lfs_telemetry.telemetry.protocol.insim import (
    InSimClient,
    InSimConnectError,
    InSimHandshakeError,
    InSimVersionError,
)
from tests._fake_insim import (
    FakeInSim,
    is_lap,
    is_mci,
    is_npl,
    is_pll,
    is_rst,
    is_sta,
    is_tiny,
    is_ver,
    until,
)
from tests._wire import ISP, TINY, read_cstruct

IS_ISI = (
    ("byte", "Size"),
    ("byte", "Type"),
    ("byte", "ReqI"),
    ("byte", "Zero"),
    ("word", "UDPPort"),
    ("word", "Flags"),
    ("byte", "InSimVer"),
    ("byte", "Prefix"),
    ("word", "Interval"),
    ("char[16]", "Admin"),
    ("char[16]", "IName"),
)


# ---------------------------------------------------------------------------
# Handshake
# ---------------------------------------------------------------------------


async def test_start_asks_for_the_version_and_records_it():
    def answer(req_i: int) -> list[bytes]:
        return [is_ver(req_i=req_i, version=b"0.8B33", product=b"S3")]

    async with FakeInSim(answer_isi=answer) as lfs:
        client = InSimClient("127.0.0.1", lfs.port, request_mci=True, mci_interval_ms=150)
        await client.start()
        try:
            conn = await lfs.connection(0)
            assert conn.isi is not None
            isi = read_cstruct(conn.isi, *IS_ISI)
            # "ReqI: If non-zero LFS will send an IS_VER packet".
            assert isi["ReqI"] != 0
            assert isi["InSimVer"] == 10
            # No prefix: on a host it would hide "!" chat commands from everybody.
            assert isi["Prefix"] == 0
            # ISF_LOCAL | ISF_MCI | ISF_CON | ISF_OBH | ISF_HLV, MCI every 150 ms.
            assert isi["Flags"] == 4 | 32 | 64 | 128 | 256
            assert isi["Interval"] == 150

            ctx = client.context
            assert (ctx.lfs_version, ctx.lfs_product, ctx.insim_version) == ("0.8B33", "S3", 10)
            assert ctx.snapshot()["lfs_version"] == "0.8B33"
        finally:
            await client.stop()


async def test_packets_that_arrive_before_is_ver_are_not_lost():
    def answer(req_i: int) -> list[bytes]:
        return [is_sta(track=b"AS5R"), is_ver(req_i=req_i)]

    async with FakeInSim(answer_isi=answer) as lfs, InSimClient("127.0.0.1", lfs.port) as client:
        assert client.context.track == "AS5R"
        assert client.context.insim_version == 10


@pytest.mark.parametrize("insim_ver", [9, 11])
async def test_another_insim_version_is_refused(insim_ver):
    """InSim 9 lays out IS_CON / IS_OBH / IS_HLV differently: do not guess."""

    def answer(req_i: int) -> list[bytes]:
        return [is_ver(req_i=req_i, version=b"0.7F", insim_ver=insim_ver)]

    async with FakeInSim(answer_isi=answer) as lfs:
        client = InSimClient("127.0.0.1", lfs.port)
        with pytest.raises(InSimVersionError, match=f"InSim {insim_ver}") as failure:
            await client.start()
        assert "0.7F" in str(failure.value)
        # The connection was given up, not left open behind the error.
        conn = await lfs.connection(0)
        await asyncio.wait_for(conn.closed.wait(), 5.0)
        await client.stop()  # stopping a client that never started is harmless


async def test_no_answer_to_is_isi_fails_after_the_handshake_timeout():
    async with FakeInSim(answer_isi=lambda req_i: None) as lfs:
        client = InSimClient("127.0.0.1", lfs.port, handshake_timeout_s=0.2)
        started = asyncio.get_running_loop().time()
        with pytest.raises(InSimHandshakeError, match="IS_VER"):
            await client.start()
        assert asyncio.get_running_loop().time() - started < 3.0


async def test_lfs_hanging_up_during_the_handshake_is_reported():
    """What LFS does when the admin password is wrong."""
    async with FakeInSim(answer_isi=lambda req_i: "close") as lfs:
        client = InSimClient("127.0.0.1", lfs.port, connect_retry_interval_s=0.01)
        with pytest.raises(InSimHandshakeError, match="admin password"):
            await client.start()
        # Waiting for LFS (the retry interval) does not mean retrying this.
        assert len(lfs.connections) == 1


async def test_a_stream_that_is_not_insim_is_reported():
    async with FakeInSim(answer_isi=lambda req_i: [bytes(8)]) as lfs:
        client = InSimClient("127.0.0.1", lfs.port)
        with pytest.raises(InSimHandshakeError, match="does not speak InSim"):
            await client.start()


async def test_an_unusable_admin_password_fails_before_connecting():
    async with FakeInSim() as lfs:
        client = InSimClient("127.0.0.1", lfs.port, admin_password="x" * 17)
        with pytest.raises(ValueError, match="Admin"):
            await client.start()
        assert lfs.connections == []


# ---------------------------------------------------------------------------
# Connecting
# ---------------------------------------------------------------------------


async def test_a_host_name_that_does_not_resolve_is_not_retried(monkeypatch):
    calls = 0

    async def no_such_host(host, port):
        nonlocal calls
        calls += 1
        raise socket.gaierror(11001, "getaddrinfo failed")

    monkeypatch.setattr(asyncio, "open_connection", no_such_host)
    client = InSimClient("lfs.invalid", 29999, connect_retry_interval_s=0.01)

    with pytest.raises(InSimConnectError, match=r"lfs\.invalid") as failure:
        await asyncio.wait_for(client.start(), 5.0)

    assert calls == 1
    assert failure.value.retryable is False


async def test_a_refused_connection_is_retried_when_waiting_for_lfs(monkeypatch, caplog):
    real_open = asyncio.open_connection
    calls = 0

    async def refused_twice(host, port):
        nonlocal calls
        calls += 1
        if calls <= 2:
            raise ConnectionRefusedError(10061, "refused")
        return await real_open(host, port)

    async with FakeInSim() as lfs:
        monkeypatch.setattr(asyncio, "open_connection", refused_twice)
        client = InSimClient("127.0.0.1", lfs.port, connect_retry_interval_s=0.01)
        with caplog.at_level("WARNING", logger=insim.__name__):
            await asyncio.wait_for(client.start(), 5.0)
        try:
            assert calls == 3
            assert client.context.insim_version == 10
            # The Studio's capture tab looks for this line to show "waiting".
            assert any("[insim] waiting for LFS" in r.getMessage() for r in caplog.records)
        finally:
            await client.stop()


async def test_a_refused_connection_fails_at_once_without_a_retry_interval(monkeypatch):
    async def refused(host, port):
        raise ConnectionRefusedError(10061, "refused")

    monkeypatch.setattr(asyncio, "open_connection", refused)
    client = InSimClient("127.0.0.1", 29999)

    with pytest.raises(InSimConnectError, match=r"127\.0\.0\.1:29999") as failure:
        await client.start()

    assert isinstance(failure.value, ConnectionError)  # still an OSError for callers
    assert failure.value.retryable is True


async def test_a_connection_that_never_completes_times_out(monkeypatch):
    async def black_hole(host, port):
        await asyncio.sleep(60)

    monkeypatch.setattr(asyncio, "open_connection", black_hole)
    client = InSimClient("10.255.255.1", 29999, connect_timeout_s=0.1)

    with pytest.raises(InSimConnectError, match="no answer"):
        await asyncio.wait_for(client.start(), 5.0)


@pytest.mark.parametrize("port", [0, 65536, -1])
async def test_an_impossible_port_is_refused(port):
    with pytest.raises(ValueError, match="port"):
        await InSimClient("127.0.0.1", port).start()


# ---------------------------------------------------------------------------
# State at connect, keep-alive, shutdown
# ---------------------------------------------------------------------------


async def test_the_current_state_is_requested_at_connect():
    on_tiny = {
        TINY["TINY_SST"]: lambda req_i: [is_sta(req_i=req_i, track=b"BL1", view_plid=4)],
        TINY["TINY_NPL"]: lambda req_i: [is_npl(4, req_i=req_i)],
        TINY["TINY_RST"]: lambda req_i: [is_rst(req_i=req_i, timing=0x40 | 2, flags=64 | 128)],
    }
    async with FakeInSim(on_tiny=on_tiny) as lfs, InSimClient("127.0.0.1", lfs.port) as client:
        conn = await lfs.connection(0)
        await until(lambda: len(conn.tiny_requests()) >= 4)
        requests = conn.tiny_requests()[:4]
        assert {sub_t for sub_t, _ in requests} == {
            TINY["TINY_SST"],
            TINY["TINY_NCN"],
            TINY["TINY_NPL"],
            TINY["TINY_RST"],
        }
        # "In each case, ReqI must be non-zero".
        assert all(req_i != 0 for _, req_i in requests)

        ctx = client.context
        await until(lambda: ctx.num_splits is not None and ctx.track is not None)
        # Known without waiting for the next race start:
        assert ctx.num_splits == 2
        assert ctx.host_flags == 64 | 128
        assert (ctx.num_nodes, ctx.finish_node) == (402, 364)
        assert (ctx.track, ctx.view_player_id) == ("BL1", 4)
        assert set(ctx.players) == {4}


@pytest.mark.parametrize("incoming_local", [False, True])
async def test_takeover_requests_fresh_ownership_before_restoring_camera_or_driver(incoming_local):
    async with FakeInSim() as lfs, InSimClient("127.0.0.1", lfs.port) as client:
        conn = await lfs.connection(0)
        await until(lambda: len(conn.tiny_requests()) >= 4)
        await conn.send(is_sta(view_plid=1), is_npl(1, ucid=3, ptype=4), is_mci(1))
        await until(lambda: client.spectator_camera().choices == {1})
        previous = client.spectator_camera()
        await conn.send(bytes((2, ISP["ISP_TOC"], 0, 1, 3, 5, 0, 0)))
        await until(lambda: len(conn.tiny_requests()) >= 5)
        sub_t, req = conn.tiny_requests()[4]
        assert sub_t == TINY["TINY_NPL"] and req
        assert not client.context.viewing_local_driver and not client.spectator_camera().choices
        await conn.send(is_npl(1, req_i=req, ucid=5, ptype=0 if incoming_local else 4))
        if incoming_local:
            await until(lambda: client.context.viewing_local_driver)
            assert not client.spectator_camera().choices
        else:
            await until(lambda: client.spectator_camera().choices == {1})
            assert not client.context.viewing_local_driver
        assert not client.set_spectator_camera(previous, 1, 0)
        assert not any(packet[1] == ISP["ISP_SCC"] for packet in conn.received)


async def test_version_names_and_player_list_end_to_end():
    """What LFS sends, over a socket: the version is recorded, a name in
    another alphabet is readable, and IS_PLL and TINY_CLR leave a clean state.
    """

    def answer(req_i: int) -> list[bytes]:
        return [is_ver(req_i=req_i, version=b"0.8B", product=b"S3")]

    async with FakeInSim(answer_isi=answer) as lfs, InSimClient("127.0.0.1", lfs.port) as client:
        ctx = client.context
        assert (ctx.lfs_version, ctx.insim_version) == ("0.8B", 10)

        conn = await lfs.connection(0)
        await conn.send(
            is_sta(track=b"BL1", view_plid=1),
            is_npl(
                1, pname=b"^1^C\xc8\xe2\xe0\xed ^7^LP.", plate=b"^E\x8a-1"
            ),  # red Cyrillic "Ivan"
            is_npl(2, ucid=5, ptype=4, pname=b"^J\x83^\x83i\x83J"),  # katakana "Tanaka"
            is_mci(1, 2),
        )
        await until(lambda: set(ctx.players) == {1, 2} and ctx.last_mci is not None)
        assert ctx.players[1].player_name == "\u0418\u0432\u0430\u043d P."
        assert ctx.players[1].plate == "\u0160-1"
        assert ctx.players[2].player_name == "\u30bf\u30ca\u30ab"

        await conn.send(is_pll(2))
        await until(lambda: set(ctx.players) == {1})
        assert [car.player_id for car in ctx.last_mci.cars] == [1]
        assert ctx.snapshot()["num_players"] == 1

        await conn.send(is_tiny(TINY["TINY_CLR"]))
        await until(lambda: ctx.players == {})
        assert ctx.last_mci is None
        assert ctx.view_player_id is None
        assert ctx.snapshot()["num_players"] == 0


async def test_stop_tells_lfs_to_close_the_connection():
    async with FakeInSim() as lfs:
        client = InSimClient("127.0.0.1", lfs.port)
        await client.start()
        conn = await lfs.connection(0)
        await client.stop()
        await asyncio.wait_for(conn.closed.wait(), 5.0)
        # "ReqI: 0 / SubT: TINY_CLOSE (close this connection)", and nothing after it.
        assert conn.received[-1] == bytes([4 // 4, ISP["ISP_TINY"], 0, TINY["TINY_CLOSE"]])


async def test_the_keep_alive_of_lfs_is_answered():
    async with FakeInSim() as lfs, InSimClient("127.0.0.1", lfs.port):
        conn = await lfs.connection(0)
        await until(lambda: len(conn.tiny_requests()) >= 4)
        assert (TINY["TINY_NONE"], 0) not in conn.tiny_requests()
        await conn.send(is_tiny(TINY["TINY_NONE"]))
        # "You should reply with a blank IS_TINY packet".
        await until(lambda: (TINY["TINY_NONE"], 0) in conn.tiny_requests())


async def test_a_packet_that_cannot_be_parsed_does_not_stop_the_client(caplog):
    async with FakeInSim() as lfs, InSimClient("127.0.0.1", lfs.port) as client:
        conn = await lfs.connection(0)
        truncated_lap = bytes([8 // 4, ISP["ISP_LAP"], 0, 7, 1, 2, 3, 4])
        with caplog.at_level("WARNING", logger=insim.__name__):
            await conn.send(truncated_lap, truncated_lap, is_lap(7, ltime=88_000))
            await until(lambda: client.context.last_lap_ms.get(7) == 88_000)
        warnings = [r for r in caplog.records if "cannot handle packet" in r.getMessage()]
        assert len(warnings) == 1  # the second identical failure is not logged again


# ---------------------------------------------------------------------------
# events()
# ---------------------------------------------------------------------------


async def test_events_are_only_buffered_for_a_listener(monkeypatch):
    monkeypatch.setattr(insim, "_EVENT_QUEUE_MAX", 4)
    async with FakeInSim() as lfs, InSimClient("127.0.0.1", lfs.port) as client:
        conn = await lfs.connection(0)
        # Nobody listens yet: these are folded into the context and dropped.
        await conn.send(is_npl(1), is_npl(2))
        await until(lambda: set(client.context.players) == {1, 2})

        events = client.events()
        first = asyncio.ensure_future(anext(events))
        await asyncio.sleep(0)  # let the listener subscribe
        await conn.send(is_npl(3))
        assert (await asyncio.wait_for(first, 5.0)).player_id == 3

        # A listener that stops reading keeps the newest events only.
        await conn.send(*[is_npl(plid) for plid in range(10, 20)])
        await until(lambda: 19 in client.context.players)
        kept = [(await asyncio.wait_for(anext(events), 5.0)).player_id for _ in range(4)]
        assert kept == [16, 17, 18, 19]
        await events.aclose()


def test_a_packet_handled_is_not_a_line_in_a_log_that_starts_at_info(caplog):
    """Studio logs from INFO up, and the spectator connection of Observer runs inside it.

    One line for every packet, ten and more a second, turned its five files
    over within the hour: the warnings the log is kept for were gone.
    """
    client = InSimClient()
    client.context.connected = True
    with caplog.at_level(logging.INFO, logger=insim.__name__):
        client._dispatch(is_sta(view_plid=3, in_game_cam=2, flags=1, track=b"BL1"))
        client._dispatch(is_mci(3))
    assert [r.getMessage() for r in caplog.records if "InSim RX" in r.getMessage()] == []
    # Whoever asks for the trace still gets it (``capture --debug-insim``).
    with caplog.at_level(logging.DEBUG, logger=insim.__name__):
        client._dispatch(is_mci(3))
    assert len([r for r in caplog.records if "InSim RX" in r.getMessage()]) == 1
