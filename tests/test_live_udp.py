"""The OutSim / OutGauge listeners of LiveTelemetry (ERR-46).

Datagrams are laid out from ``struct OutSimPack2`` (OutSimPack.txt) and
``struct OutGaugePack`` / ``struct OutSimPack`` (InSim.txt) with
:mod:`tests._wire` and, in the end-to-end tests, sent over real loopback
UDP sockets to ports the OS picked.
"""

from __future__ import annotations

import asyncio
import socket
import sys

import pytest

from lfs_telemetry.telemetry import live as live_module
from lfs_telemetry.telemetry.live import (
    LiveTelemetry,
    UdpPortInUseError,
    _PendingByTime,
    default_bind_host,
    open_udp_listener,
)
from lfs_telemetry.telemetry.protocol.insim import InSimVersionError
from lfs_telemetry.telemetry.protocol.packets import OutGaugePacket, OutSimPacket
from tests._fake_insim import FakeInSim, is_ver, until
from tests._wire import cstruct

OS_MAIN = (
    ("Vector", "AngVel", (0.0, 0.0, 0.5)),
    ("float", "Heading", 1.0),
    ("float", "Pitch", 0.0),
    ("float", "Roll", 0.0),
    ("Vector", "Accel", (1.0, 2.0, 9.75)),
    ("Vector", "Vel", (10.0, 20.0, 0.0)),
    ("Vec", "Pos", (65536, 131072, 0)),
)


def outsim_pack(time_ms: int) -> bytes:
    """``struct OutSimPack`` without ID: what LFS sends with OutSim Opts 0 (64 bytes)."""
    return cstruct(("unsigned", "Time", time_ms), *OS_MAIN)


def outsim_pack2(time_ms: int, *, header: bytes = b"LFST") -> bytes:
    """``struct OutSimPack2`` with OutSim Opts 1ff (280 bytes)."""
    wheel = cstruct(
        ("float[7]", "SuspDeflect .. LeanRelToRoad", (0.0, 0.0, 0.0, 0.0, 1000.0, 0.0, 0.0)),
        ("byte[4]", "AirTemp SlipFraction Touching Sp3", (60, 0, 1, 0)),
        ("float[2]", "SlipRatio TanSlipAngle", (0.0, 0.0)),
    )
    return cstruct(
        ("char[4]", "L F S T", header),
        ("int", "ID", 1),
        ("unsigned", "Time", time_ms),
        *OS_MAIN,
        ("float[5]", "OSInputs", (0.5, 0.0, 0.0, 0.0, 0.0)),
        ("byte[4]", "Gear Sp1 Sp2 Sp3", (3, 0, 0, 0)),
        ("float[2]", "EngineAngVel MaxTorqueAtVel", (500.0, 150.0)),
        ("float[2]", "CurrentLapDist IndexedDistance", (100.0, 200.0)),
        ("OutSimWheel[4]", "OSWheels", [wheel] * 4),
        ("float[2]", "SteerTorque Spare", (0.0, 0.0)),
    )


def outgauge_pack(time_ms: int) -> bytes:
    """``struct OutGaugePack`` without ID (92 bytes)."""
    return cstruct(
        ("unsigned", "Time", time_ms),
        ("char[4]", "Car", b"XFG"),
        ("word", "Flags", 0),
        ("byte", "Gear", 3),
        ("byte", "PLID", 1),
        (
            "float[7]",
            "Speed RPM Turbo EngTemp Fuel OilPressure OilTemp",
            (30.0, 5000.0, 0, 90, 0.5, 4, 95),
        ),
        ("unsigned", "DashLights", 0),
        ("unsigned", "ShowLights", 0),
        ("float[3]", "Throttle Brake Clutch", (0.5, 0.0, 0.0)),
        ("char[16]", "Display1", b"Fuel 50%"),
        ("char[16]", "Display2", b""),
    )


def test_the_fixture_datagrams_have_the_documented_sizes():
    assert (len(outsim_pack(1)), len(outsim_pack2(1)), len(outgauge_pack(1))) == (64, 280, 92)


def send_udp(port: int, *datagrams: bytes) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
        for datagram in datagrams:
            sender.sendto(datagram, ("127.0.0.1", port))


class Clock:
    """Stands in for the ``time`` module inside ``live``: moved by hand."""

    def __init__(self) -> None:
        self.now = 1000.0

    def monotonic(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock(monkeypatch) -> Clock:
    fake = Clock()
    monkeypatch.setattr(live_module, "time", fake)
    return fake


def warnings_of(caplog) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name == live_module.__name__]


# ---------------------------------------------------------------------------
# (a) the ports are ours alone, or the capture says why it cannot start
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("second_host", ["127.0.0.1", "0.0.0.0"])
def test_a_second_listener_on_the_same_port_is_refused(second_host):
    first = open_udp_listener("127.0.0.1", 0, "OutSim")
    port = first.getsockname()[1]
    try:
        with pytest.raises(UdpPortInUseError, match=rf"UDP port {port} \(OutSim\)") as failure:
            open_udp_listener(second_host, port, "OutSim")
        assert "already in use" in str(failure.value)
        assert "another capture" in str(failure.value)
        assert isinstance(failure.value, OSError) and failure.value.errno
    finally:
        first.close()
    open_udp_listener("127.0.0.1", port, "OutSim").close()  # free again once released


@pytest.mark.skipif(sys.platform != "win32", reason="SO_EXCLUSIVEADDRUSE is a Windows option")
def test_windows_sockets_are_exclusive_not_shareable():
    sock = open_udp_listener("127.0.0.1", 0)
    try:
        assert sock.getsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE) == 1
        # SO_REUSEADDR is what let two captures bind the same port.
        assert sock.getsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR) == 0
    finally:
        sock.close()


def test_the_receive_buffer_is_raised():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as plain:
        default = plain.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
    sock = open_udp_listener("127.0.0.1", 0)
    try:
        size = sock.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
        assert size >= default  # other systems may clamp the request
        if sys.platform == "win32":
            assert size == 1 << 20
        assert sock.getblocking() is False
    finally:
        sock.close()


async def test_a_second_capture_fails_with_the_port_in_the_message():
    async with LiveTelemetry(outsim_port=0, outgauge_port=0) as running:
        # The OutSim port is free for the second capture, the OutGauge one is not.
        second = LiveTelemetry(outsim_port=0, outgauge_port=running.outgauge_port)
        with pytest.raises(UdpPortInUseError, match=rf"{running.outgauge_port} \(OutGauge\)"):
            await second.start()
        # The half-started capture left nothing open: its OutSim port is free.
        assert second.outsim_port not in (0, running.outsim_port)
        open_udp_listener("127.0.0.1", second.outsim_port).close()

        both = LiveTelemetry(running.outsim_port, running.outgauge_port)
        with pytest.raises(UdpPortInUseError, match=rf"{running.outsim_port} \(OutSim\)"):
            await both.start()


@pytest.mark.parametrize(
    ("insim_host", "bind_host"),
    [
        (None, "127.0.0.1"),  # no InSim: LFS is taken to be on this machine
        ("127.0.0.1", "127.0.0.1"),
        ("localhost", "127.0.0.1"),
        ("LocalHost", "127.0.0.1"),
        ("127.8.9.10", "127.0.0.1"),
        ("::1", "127.0.0.1"),
        ("", "127.0.0.1"),
        ("192.168.1.20", "0.0.0.0"),  # LFS on another machine sends over the network
        ("lfs-box", "0.0.0.0"),
    ],
)
def test_default_bind_address(insim_host, bind_host):
    assert default_bind_host(insim_host) == bind_host
    assert LiveTelemetry(insim_host=insim_host).bind_host == bind_host
    # An explicit address always wins.
    assert LiveTelemetry(bind_host="0.0.0.0", insim_host=insim_host).bind_host == "0.0.0.0"
    assert LiveTelemetry(bind_host="127.0.0.1", insim_host=insim_host).bind_host == "127.0.0.1"


def test_the_cli_can_name_the_bind_address():
    """Remote LFS without InSim: nothing tells the listener to open up but the user."""
    import argparse

    from lfs_telemetry.cli._common import _add_lfs_flags

    parser = argparse.ArgumentParser()
    _add_lfs_flags(parser)
    assert parser.parse_args([]).bind_host is None  # decided by default_bind_host()
    assert parser.parse_args(["--bind-host", "0.0.0.0"]).bind_host == "0.0.0.0"


# ---------------------------------------------------------------------------
# (b) the pairing buffer
# ---------------------------------------------------------------------------


def _outsim(time_ms: int) -> OutSimPacket:
    return OutSimPacket.parse(outsim_pack(time_ms))


def _outgauge(time_ms: int) -> OutGaugePacket:
    return OutGaugePacket.parse(outgauge_pack(time_ms))


def test_an_outsim_only_stream_keeps_the_pairing_buffer_bounded():
    """OutGauge switched off: 100 s of OutSim at 100 Hz must not pile up."""
    buffer = _PendingByTime(window_ms=50)
    largest = 0
    for n in range(10_000):
        assert buffer.add_outsim(_outsim(n * 10)) is None
        largest = max(largest, len(buffer.pending))

    assert largest <= 6  # 50 ms of packets 10 ms apart
    assert buffer.unpaired_outsim == 10_000 - len(buffer.pending)
    assert buffer.unpaired_outgauge == 0


def test_the_pairing_buffer_is_also_bounded_in_size():
    """Whatever the time stamps say (a huge window), the count is capped."""
    buffer = _PendingByTime(window_ms=10**9, max_pending=64)
    for n in range(1_000):
        buffer.add_outgauge(_outgauge(n * 10))
        assert len(buffer.pending) <= 64
    assert sorted(buffer.pending)[0] == (1_000 - 64) * 10  # the newest are the ones kept
    assert buffer.unpaired_outgauge == 1_000 - 64


def test_packets_with_the_same_time_stamp_are_paired_in_either_order():
    buffer = _PendingByTime(window_ms=50)
    assert buffer.add_outsim(_outsim(100)) is None
    first = buffer.add_outgauge(_outgauge(100))
    assert first is not None and first.is_complete and first.time_ms == 100

    assert buffer.add_outgauge(_outgauge(110)) is None  # OutGauge first this time
    second = buffer.add_outsim(_outsim(110))
    assert second is not None and second.time_ms == 110

    assert buffer.pending == {}
    assert (buffer.unpaired_outsim, buffer.unpaired_outgauge) == (0, 0)


def test_a_partner_that_comes_too_late_is_not_paired():
    buffer = _PendingByTime(window_ms=50)
    buffer.add_outsim(_outsim(100))
    for t in range(110, 200, 10):
        buffer.add_outsim(_outsim(t))
        buffer.add_outgauge(_outgauge(t))
    assert 100 not in buffer.pending  # gave up waiting: more than 50 ms old
    assert buffer.unpaired_outsim == 1

    assert buffer.add_outgauge(_outgauge(100)) is None
    assert buffer.pending == {}
    assert buffer.unpaired_outgauge == 1


def test_lfs_time_going_back_starts_afresh():
    """A new session restarts the LFS clock: the old stamps never come back."""
    buffer = _PendingByTime(window_ms=50)
    for t in (500_000, 500_010, 500_020):
        buffer.add_outsim(_outsim(t))
    assert len(buffer.pending) == 3

    assert buffer.add_outsim(_outsim(40)) is None
    assert list(buffer.pending) == [40]
    assert buffer.unpaired_outsim == 3
    paired = buffer.add_outgauge(_outgauge(40))
    assert paired is not None and paired.time_ms == 40


def test_outsim_without_outgauge_is_reported(caplog, clock):
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)
    with caplog.at_level("WARNING", logger=live_module.__name__):
        for n in range(700):  # 7 s at 100 Hz
            clock.advance(0.01)
            assert live._on_outsim_datagram(outsim_pack2(n * 10)) is None

    assert len(live._buffer.pending) <= 6
    messages = warnings_of(caplog)
    assert len(messages) == 1  # said once, not for each of the 200 packets after 5 s
    assert "no sample for 5 s" in messages[0]
    assert "no OutGauge datagram on port 30001" in messages[0]
    assert "OutGauge Mode" in messages[0]

    clock.advance(10.0)
    with caplog.at_level("WARNING", logger=live_module.__name__):
        live._on_outsim_datagram(outsim_pack2(7_010))
    assert len(warnings_of(caplog)) == 2  # and again while it lasts, every 10 s


# ---------------------------------------------------------------------------
# (c) datagrams that cannot be used
# ---------------------------------------------------------------------------


def test_a_datagram_of_unknown_size_is_counted_and_reported(caplog, clock):
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)  # OutSim Opts 1ff
    with caplog.at_level("WARNING", logger=live_module.__name__):
        # LFS configured with "OutSim Opts 1fd" (no ID) sends 276 bytes.
        assert live._on_outsim_datagram(bytes(276)) is None

    assert live.ignored_datagrams == {"OutSim": 1, "OutGauge": 0}
    (message,) = warnings_of(caplog)
    assert "OutSim: ignored 1 datagram(s) on port 30000" in message
    assert "276 bytes" in message  # the size received ...
    assert "280 bytes for OutSim Opts 1ff" in message  # ... and the sizes expected
    assert "64 bytes" in message and "68" in message
    assert "'OutSim Opts' in cfg.txt" in message

    # More of the same within 10 s is counted, not logged ...
    with caplog.at_level("WARNING", logger=live_module.__name__):
        for _ in range(500):
            live._on_outsim_datagram(bytes(276))
    assert len(warnings_of(caplog)) == 1
    assert live.ignored_datagrams["OutSim"] == 501
    # ... and summed up in the next warning.
    clock.advance(10.5)
    with caplog.at_level("WARNING", logger=live_module.__name__):
        live._on_outsim_datagram(bytes(276))
    assert "ignored 501 datagram(s)" in warnings_of(caplog)[-1]


def test_an_outgauge_datagram_of_unknown_size_is_reported(caplog, clock):
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)
    with caplog.at_level("WARNING", logger=live_module.__name__):
        assert live._on_outgauge_datagram(bytes(100)) is None
    (message,) = warnings_of(caplog)
    assert "OutGauge: ignored 1 datagram(s) on port 30001" in message
    assert "100 bytes" in message and "92 bytes" in message and "96" in message


def test_a_datagram_of_the_right_size_without_the_header_is_reported(caplog, clock):
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)
    with caplog.at_level("WARNING", logger=live_module.__name__):
        assert live._on_outsim_datagram(outsim_pack2(100, header=b"XXXX")) is None
    assert live.ignored_datagrams["OutSim"] == 1
    assert "LFST" in warnings_of(caplog)[0]


def test_basic_outsim_is_still_accepted_next_to_the_extended_layout():
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)
    assert live._on_outsim_datagram(outsim_pack(100)) is None
    assert live._on_outsim_datagram(outsim_pack2(110)) is None
    assert sorted(live._buffer.pending) == [100, 110]
    assert live._buffer.pending[100].outsim2 is None
    assert live._buffer.pending[110].outsim2 is not None
    assert live.ignored_datagrams["OutSim"] == 0


def test_the_extended_layout_wins_when_its_size_is_also_a_basic_size():
    """Opts 0x0d (header, time, main) is 68 bytes, like basic OutSim with an ID."""
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001, outsim_opts=0x0D)
    datagram = cstruct(("char[4]", "L F S T", b"LFST"), ("unsigned", "Time", 4321), *OS_MAIN)
    assert len(datagram) == 68

    assert live._on_outsim_datagram(datagram) is None

    # Read as basic OutSim, "LFST" would have been the time stamp.
    assert list(live._buffer.pending) == [4321]
    assert live._buffer.pending[4321].outsim2 is not None


@pytest.mark.parametrize("opts", [0x80, 0x1FF & ~0x04, 0x1FF & ~0x08, 0x01])
def test_options_that_cannot_produce_a_sample_are_refused(opts):
    """Without the time stamp or the main block every packet would be dropped."""
    with pytest.raises(ValueError, match="OSO_TIME"):
        LiveTelemetry(outsim_opts=opts)


def test_opts_zero_expects_basic_outsim_only(caplog, clock):
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001, outsim_opts=0)
    assert live._on_outsim_datagram(outsim_pack(100)) is None
    assert list(live._buffer.pending) == [100]
    with caplog.at_level("WARNING", logger=live_module.__name__):
        assert live._on_outsim_datagram(outsim_pack2(110)) is None
    (message,) = warnings_of(caplog)
    assert "280 bytes" in message and "64 bytes" in message


# ---------------------------------------------------------------------------
# End to end over UDP: fusion, (d) the backlog, (f) failures
# ---------------------------------------------------------------------------


async def test_datagrams_sent_over_udp_come_out_as_fused_samples():
    async with LiveTelemetry(outsim_port=0, outgauge_port=0) as live:
        assert live.bind_host == "127.0.0.1"
        assert live.outsim_port and live.outgauge_port
        samples = live.samples()
        for time_ms in (1000, 1010):
            send_udp(live.outsim_port, outsim_pack2(time_ms))
            send_udp(live.outgauge_port, outgauge_pack(time_ms))
        first = await asyncio.wait_for(anext(samples), 5.0)
        second = await asyncio.wait_for(anext(samples), 5.0)

    assert (first.time_ms, second.time_ms) == (1000, 1010)
    assert first.outsim is not None and first.outsim.vel == (10.0, 20.0, 0.0)
    assert first.outgauge is not None and first.outgauge.car == "XFG"
    assert first.outsim2 is not None and first.outsim2.wheels is not None
    assert first.race_context is None  # no InSim in this capture


async def test_what_lfs_sent_before_insim_connected_is_discarded():
    """LFS already sending while the capture waits for InSim: no stale backlog."""
    async with FakeInSim(answer_isi=lambda req_i: None) as lfs:
        live = LiveTelemetry(
            outsim_port=0, outgauge_port=0, insim_host="127.0.0.1", insim_port=lfs.port
        )
        starting = asyncio.ensure_future(live.start())
        try:
            conn = await lfs.connection(0)
            await until(lambda: conn.isi is not None)
            # The ports are bound, InSim is still shaking hands, LFS is sending.
            assert not starting.done()
            for time_ms in range(100, 600, 10):
                send_udp(live.outsim_port, outsim_pack2(time_ms))
                send_udp(live.outgauge_port, outgauge_pack(time_ms))
            await asyncio.sleep(0.05)

            await conn.send(is_ver(req_i=conn.isi[2]))  # InSim is up at last
            await asyncio.wait_for(starting, 5.0)

            send_udp(live.outsim_port, outsim_pack2(900_000))
            send_udp(live.outgauge_port, outgauge_pack(900_000))
            sample = await asyncio.wait_for(anext(live.samples()), 5.0)
            assert sample.time_ms == 900_000  # not one of the 50 stale pairs
            assert sample.race_context is live.race_context is not None
            assert sample.race_context.connected is True
        finally:
            await live.stop()


async def test_a_reader_that_fails_ends_samples_with_its_error(monkeypatch):
    live = LiveTelemetry(outsim_port=0, outgauge_port=0)

    def broken(data: bytes):
        raise RuntimeError("OutGauge decoder exploded")

    monkeypatch.setattr(live, "_on_outgauge_datagram", broken)
    async with live:
        send_udp(live.outsim_port, outsim_pack2(1000))
        send_udp(live.outgauge_port, outgauge_pack(1000))
        with pytest.raises(RuntimeError, match="decoder exploded"):
            await asyncio.wait_for(anext(live.samples()), 5.0)
        # Not a one-off: the pipeline is down and keeps saying so.
        with pytest.raises(RuntimeError, match="decoder exploded"):
            await asyncio.wait_for(anext(live.samples()), 5.0)


async def test_an_insim_client_that_gives_up_ends_samples_with_its_error():
    versions = iter([10, 9])

    def answer(req_i: int) -> list[bytes]:
        return [is_ver(req_i=req_i, insim_ver=next(versions))]

    async with FakeInSim(answer_isi=answer) as lfs:
        live = LiveTelemetry(
            outsim_port=0, outgauge_port=0, insim_host="127.0.0.1", insim_port=lfs.port
        )
        async with live:
            first = await lfs.connection(0)
            await first.close()  # LFS restarts ... as a version that speaks InSim 9
            with pytest.raises(InSimVersionError, match="InSim 9"):
                await asyncio.wait_for(anext(live.samples()), 10.0)


async def test_a_failed_start_releases_the_udp_ports():
    async with FakeInSim(answer_isi=lambda req_i: [is_ver(req_i=req_i, insim_ver=9)]) as lfs:
        live = LiveTelemetry(
            outsim_port=0, outgauge_port=0, insim_host="127.0.0.1", insim_port=lfs.port
        )
        with pytest.raises(InSimVersionError):
            await live.start()
        assert live.outsim_port and live.outgauge_port  # they were bound ...
        open_udp_listener("127.0.0.1", live.outsim_port).close()  # ... and are free again
        open_udp_listener("127.0.0.1", live.outgauge_port).close()
        await live.stop()  # harmless after a failed start
