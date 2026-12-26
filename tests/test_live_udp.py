"""The OutSim / OutGauge listeners of LiveTelemetry (ERR-46).

Datagrams are laid out from ``struct OutSimPack2`` (OutSimPack.txt) and
``struct OutGaugePack`` / ``struct OutSimPack`` (InSim.txt) with
:mod:`tests._wire` and, in the end-to-end tests, sent over real loopback
UDP sockets to ports the OS picked.
"""

from __future__ import annotations

import argparse
import asyncio
import itertools
import json
import math
import re
import socket
import sys
import threading
import time
from pathlib import Path

import pytest

from lfs_telemetry.telemetry import live as live_module
from lfs_telemetry.telemetry.live import (
    LiveTelemetry,
    UdpPortInUseError,
    _PendingByTime,
    default_bind_host,
    open_udp_listener,
)
from lfs_telemetry.telemetry.protocol.insim import InSimHandshakeError, InSimVersionError
from lfs_telemetry.telemetry.protocol.packets import OutGaugePacket, OutSimPacket
from tests._fake_insim import FakeInSim, is_npl, is_sta, is_tiny, is_ver, until
from tests._wire import TINY, cstruct

DATA_DIR = Path(__file__).parent / "data"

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


@pytest.mark.parametrize(
    ("first_host", "second_host"),
    [
        ("127.0.0.1", "127.0.0.1"),
        ("127.0.0.1", "0.0.0.0"),
        # A capture of a remote LFS, then one of a local LFS: Windows answers
        # this order with "access denied" (WSAEACCES), not "address in use".
        ("0.0.0.0", "127.0.0.1"),
        ("0.0.0.0", "0.0.0.0"),
    ],
)
def test_a_second_listener_on_the_same_port_is_refused(first_host, second_host):
    first = open_udp_listener(first_host, 0, "OutSim")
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
        assert buffer.add_outsim(_outsim(n * 10)) == []
        largest = max(largest, len(buffer))

    assert largest == buffer.max_pending == 1024  # ten seconds of packets, no more
    assert buffer.unpaired_outsim == 10_000 - 1024
    assert buffer.unpaired_outgauge == 0
    assert sorted(buffer.pending)[0] == (10_000 - 1024) * 10  # the newest are the ones kept


def test_the_pairing_buffer_is_also_bounded_in_size():
    """Whatever the time stamps say (a huge window), the count is capped."""
    buffer = _PendingByTime(window_ms=10**9, max_pending=64)
    for n in range(1_000):
        buffer.add_outgauge(_outgauge(n * 10))
        assert len(buffer) <= 64
    assert sorted(buffer.pending)[0] == (1_000 - 64) * 10  # the newest are the ones kept
    assert buffer.unpaired_outgauge == 1_000 - 64


def test_packets_with_the_same_time_stamp_are_paired_in_either_order():
    buffer = _PendingByTime(window_ms=50)
    assert buffer.add_outsim(_outsim(100)) == []
    [first] = buffer.add_outgauge(_outgauge(100))
    assert first.is_complete and first.time_ms == 100

    assert buffer.add_outgauge(_outgauge(110)) == []  # OutGauge first this time
    [second] = buffer.add_outsim(_outsim(110))
    assert second.is_complete and second.time_ms == 110

    assert buffer.pending == {}
    assert (buffer.unpaired_outsim, buffer.unpaired_outgauge) == (0, 0)


@pytest.mark.parametrize("backlog", [30, 150, 1000])
def test_a_backlog_of_one_stream_waits_for_the_other(backlog):
    """After a stall the sockets are not read in step.

    The capture loop writes each lap to disk inside the loop, most of a
    second during which both sockets fill up. One reader then delivers its
    whole backlog before the other delivers anything. Measuring a packet's
    age against the newest packet of either stream threw the backlog away
    (150 + 150 packets gave no pair at all).
    """
    buffer = _PendingByTime(window_ms=50)
    times = [1_000 + n * 10 for n in range(backlog)]
    for t in times:
        assert buffer.add_outsim(_outsim(t)) == []
    paired = [sample for t in times for sample in buffer.add_outgauge(_outgauge(t))]

    assert [sample.time_ms for sample in paired] == times
    assert len(buffer) == 0
    assert (buffer.unpaired_outsim, buffer.unpaired_outgauge) == (0, 0)


def test_a_backlog_read_in_alternating_bursts_loses_nothing():
    buffer = _PendingByTime(window_ms=50)
    paired = []
    for start in range(0, 6_000, 600):  # bursts of 60 packets, OutGauge first
        burst = range(start, start + 600, 10)
        for t in burst:
            paired += buffer.add_outgauge(_outgauge(t))
        for t in burst:
            paired += buffer.add_outsim(_outsim(t))
    assert [sample.time_ms for sample in paired] == list(range(0, 6_000, 10))
    assert (buffer.unpaired_outsim, buffer.unpaired_outgauge) == (0, 0)


def test_a_packet_is_given_up_when_the_other_stream_has_passed_it():
    buffer = _PendingByTime(window_ms=50)
    buffer.add_outsim(_outsim(100))  # its OutGauge partner was lost on the way
    for t in range(110, 200, 10):
        buffer.add_outsim(_outsim(t))
        buffer.add_outgauge(_outgauge(t))
    assert 100 not in buffer.pending  # OutGauge is at 190: more than 50 ms past it
    assert buffer.unpaired_outsim == 1

    # The other way round: an OutGauge packet whose OutSim partner never came.
    buffer.add_outgauge(_outgauge(205))
    for t in range(210, 300, 10):
        buffer.add_outgauge(_outgauge(t))
        buffer.add_outsim(_outsim(t))
    assert buffer.pending == {}
    assert buffer.unpaired_outgauge == 1


def test_streams_at_different_rates_pair_what_can_be_paired():
    """OutSim Delay 1 with OutGauge Delay 2: every other OutSim packet has a partner."""
    buffer = _PendingByTime(window_ms=50)
    paired = 0
    for t in range(0, 10_000, 10):
        buffer.add_outsim(_outsim(t))
        if t % 20 == 0:
            paired += len(buffer.add_outgauge(_outgauge(t)))
        assert len(buffer) <= 8  # the ones left over do not accumulate
    assert paired == 500


def test_lfs_time_going_back_starts_afresh():
    """A new session restarts the LFS clock: the old stamps never come back."""
    buffer = _PendingByTime(window_ms=50)
    for t in (500_000, 500_010, 500_020):
        buffer.add_outsim(_outsim(t))
    assert len(buffer) == 3

    assert buffer.add_outsim(_outsim(40)) == []
    assert list(buffer.pending) == [40]  # nothing of the old clock left to pair by mistake
    assert buffer.unpaired_outsim == 3
    [paired] = buffer.add_outgauge(_outgauge(40))
    assert paired.time_ms == 40


@pytest.mark.parametrize("step_back_ms", [800, 5_000, 2**32 - 3_000])
def test_pairing_goes_on_after_the_clock_steps_back(step_back_ms):
    """Both streams restart together, by little or by a lot (or wrap at 2**32)."""
    buffer = _PendingByTime(window_ms=50)
    top = 2**32 - 1_000 if step_back_ms > 10_000 else 100_000
    paired = 0
    for t in [*range(top - 500, top, 10), *range(top - step_back_ms, top - step_back_ms + 500, 10)]:
        buffer.add_outsim(_outsim(t % 2**32))
        paired += len(buffer.add_outgauge(_outgauge(t % 2**32)))
    assert paired == 100
    assert (buffer.unpaired_outsim, buffer.unpaired_outgauge) == (0, 0)


def test_a_long_window_keeps_a_partner_that_is_a_second_late():
    buffer = _PendingByTime(window_ms=3_000)
    paired = 0
    for t in range(0, 5_000, 10):
        buffer.add_outsim(_outsim(t))
        if t >= 1_200:  # OutGauge runs 1.2 s behind
            paired += len(buffer.add_outgauge(_outgauge(t - 1_200)))
    assert paired == 380
    assert buffer.unpaired_outsim == 0


def _expected_pairs(outsim_times, outgauge_times, period):
    """The rule, written the slow way: the newest OutGauge at or before, used once."""
    pairs, used = [], set()
    for t in outsim_times:
        before = [g for g in outgauge_times if g <= t]
        if before and t - before[-1] < period and before[-1] not in used:
            used.add(before[-1])
            pairs.append((t, before[-1]))
    return pairs


def _arrivals(order, outsim_times, outgauge_times):
    """The two streams as ``(stream, time_ms)`` in one of the orders a reader can give."""
    sim = [("outsim", t) for t in outsim_times]
    gauge = [("outgauge", t) for t in outgauge_times]
    if order == "in step":  # by time stamp, as LFS sends them
        return sorted(sim + gauge, key=lambda arrival: (arrival[1], arrival[0]))
    if order == "outsim backlog first":
        return sim + gauge
    if order == "outgauge backlog first":
        return gauge + sim
    bursts = []  # alternating bursts of 40 packets
    for start in range(0, max(len(sim), len(gauge)), 40):
        first, second = (gauge, sim) if order == "bursts, outgauge first" else (sim, gauge)
        bursts += first[start : start + 40] + second[start : start + 40]
    return bursts


def _feed(buffer, arrivals):
    samples = []
    for stream, time_ms in arrivals:
        if stream == "outsim":
            samples += buffer.add_outsim(_outsim(time_ms))
        else:
            samples += buffer.add_outgauge(_outgauge(time_ms))
    return samples


ARRIVAL_ORDERS = (
    "in step",
    "outsim backlog first",
    "outgauge backlog first",
    "bursts, outgauge first",
    "bursts, outsim first",
)


@pytest.mark.parametrize("order", ARRIVAL_ORDERS)
@pytest.mark.parametrize("phase_ms", range(10))
def test_streams_out_of_phase_are_paired_whatever_the_order_of_arrival(phase_ms, order):
    """LFS 0.8D: OutGauge at ...920, ...930 and OutSim at ...913, ...923.

    Each stream has a timer of its own, and they need not tick on the same
    milliseconds. Pairing equal time stamps only, a whole session gave no
    sample. The pairs must not depend on how the two sockets were read.
    """
    outgauge_times = list(range(71_920, 73_920, 10))
    outsim_times = [t + phase_ms for t in outgauge_times]
    buffer = _PendingByTime(window_ms=50)

    samples = _feed(buffer, _arrivals(order, outsim_times, outgauge_times))

    assert all(sample.is_complete for sample in samples)
    pairs = [(sample.time_ms, sample.outgauge.time_ms) for sample in samples]
    assert pairs == _expected_pairs(outsim_times, outgauge_times, period=10)
    # The first OutSim packet that arrives when a single OutGauge packet has been
    # seen can be lost while the period is unknown; the rest is all there.
    assert len(pairs) >= len(outsim_times) - 1
    assert {sim - gauge for sim, gauge in pairs} == {phase_ms}
    assert len(buffer) <= 1


@pytest.mark.parametrize("order", ARRIVAL_ORDERS)
@pytest.mark.parametrize(
    ("outsim_period", "outgauge_period", "phase_ms"),
    [(10, 20, 3), (20, 10, 3), (10, 30, 7), (10, 50, 0), (30, 20, 5)],
)
def test_streams_at_different_rates_and_out_of_phase(
    order, outsim_period, outgauge_period, phase_ms
):
    outgauge_times = list(range(5_000, 8_000, outgauge_period))
    outsim_times = list(range(5_000 + phase_ms, 8_000, outsim_period))
    buffer = _PendingByTime(window_ms=50)

    samples = _feed(buffer, _arrivals(order, outsim_times, outgauge_times))

    pairs = [(sample.time_ms, sample.outgauge.time_ms) for sample in samples]
    expected = _expected_pairs(outsim_times, outgauge_times, outgauge_period)
    assert pairs[-len(expected) + 2 :] == expected[2:]  # all but the start, as above
    assert all(0 <= sim - gauge < outgauge_period for sim, gauge in pairs)
    assert len({gauge for _, gauge in pairs}) == len(pairs)  # each reading used once


def test_a_lost_outgauge_datagram_costs_one_sample_and_pairs_nothing_stale():
    buffer = _PendingByTime(window_ms=50)
    outgauge_times = [t for t in range(0, 1_000, 10) if t != 500]  # the one of 500 ms is lost
    outsim_times = [t + 3 for t in range(0, 1_000, 10)]

    samples = _feed(buffer, _arrivals("in step", outsim_times, outgauge_times))

    pairs = [(sample.time_ms, sample.outgauge.time_ms) for sample in samples]
    assert 503 not in [sim for sim, _ in pairs]
    assert len(pairs) == 99
    assert {sim - gauge for sim, gauge in pairs} == {3}
    assert (buffer.unpaired_outsim, buffer.unpaired_outgauge) == (1, 0)


def test_outsim_is_not_paired_with_an_outgauge_reading_that_went_stale():
    """OutGauge stops (a replay with 'OutGauge Mode 1') and OutSim goes on."""
    buffer = _PendingByTime(window_ms=50)
    samples = []
    for t in range(0, 300, 10):
        samples += buffer.add_outgauge(_outgauge(t))
        samples += buffer.add_outsim(_outsim(t + 3))
    assert len(samples) == 30
    for t in range(303, 5_000, 10):  # no more OutGauge
        assert buffer.add_outsim(_outsim(t)) == []
    assert len(buffer) == 470
    # OutGauge comes back: what waited from the gap has no reading of its time.
    assert buffer.add_outgauge(_outgauge(5_000)) == []
    assert len(buffer) == 1
    [sample] = buffer.add_outsim(_outsim(5_003))
    assert (sample.time_ms, sample.outgauge.time_ms) == (5_003, 5_000)


def test_the_same_time_stamp_sent_again_does_not_pile_up():
    buffer = _PendingByTime(window_ms=50)
    for _ in range(500):
        assert buffer.add_outsim(_outsim(1_000)) == []
    assert len(buffer) == 1
    for _ in range(500):
        buffer.add_outgauge(_outgauge(1_000))
    assert len(buffer) <= 1


def test_real_datagrams_of_lfs_0_8d_come_out_as_samples():
    """A quarter of a second of what a real LFS 0.8D sent, streams 3 ms apart."""
    recorded = json.loads((DATA_DIR / "lfs_0_8d_out_of_phase.json").read_text(encoding="utf-8"))
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)
    samples = []
    for stream, payload in recorded["datagrams"]:
        datagram = bytes.fromhex(payload)
        if stream == "outsim":
            samples += live._on_outsim_datagram(datagram)
        else:
            samples += live._on_outgauge_datagram(datagram)

    assert live.ignored_datagrams == {"OutSim": 0, "OutGauge": 0}
    assert len(samples) == 25  # of 26 OutSim packets: the first came before any OutGauge
    assert {sample.time_ms - sample.outgauge.time_ms for sample in samples} == {3}
    steps = {b.time_ms - a.time_ms for a, b in itertools.pairwise(samples)}
    assert steps == {10}
    first = samples[0]
    assert first.outgauge.car == "XFG"
    assert first.outsim2 is not None and first.outsim2.wheels is not None
    # The two streams describe the same car at the same moment.
    speed = math.hypot(*first.outsim.vel)
    assert speed == pytest.approx(first.outgauge.speed_ms, abs=0.5)
    assert live.unpaired_datagrams["OutGauge"] == 0


def test_outgauge_without_outsim_points_at_the_view(caplog, clock):
    """From an external view LFS 0.8D goes on sending OutGauge, and no OutSim."""
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)
    with caplog.at_level("WARNING", logger=live_module.__name__):
        for n in range(700):  # 7 s at 100 Hz
            clock.advance(0.01)
            assert live._on_outgauge_datagram(outgauge_pack(n * 10)) == []

    [message] = warnings_of(caplog)
    assert "no OutSim datagram on port 30000" in message
    assert "driver's view or a custom view" in message
    assert "'OutSim Mode'" in message


def test_streams_that_never_line_up_are_reported_with_their_time_stamps(caplog, clock):
    """Two clocks that have nothing to do with each other (two LFS, say)."""
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)
    with caplog.at_level("WARNING", logger=live_module.__name__):
        for n in range(700):
            clock.advance(0.01)
            assert live._on_outsim_datagram(outsim_pack2(900_000 + n * 10)) == []
            assert live._on_outgauge_datagram(outgauge_pack(n * 10)) == []

    [message] = warnings_of(caplog)
    assert "never line up" in message
    assert re.search(r"OutSim 90\d{4} ms, OutGauge \d{4} ms", message)
    assert len(live._buffer) <= 2 * live._buffer.max_pending


def test_outsim_without_outgauge_is_reported(caplog, clock):
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)
    with caplog.at_level("WARNING", logger=live_module.__name__):
        for n in range(700):  # 7 s at 100 Hz
            clock.advance(0.01)
            assert live._on_outsim_datagram(outsim_pack2(n * 10)) == []

    assert len(live._buffer) == 700
    messages = warnings_of(caplog)
    assert len(messages) == 1  # said once, not for each of the 200 packets after 5 s
    assert "arriving for 5 s without a single sample" in messages[0]
    assert "OutSim datagram(s) arrived on port 30000" in messages[0]
    assert "no OutGauge datagram on port 30001" in messages[0]
    assert "'OutGauge Mode'" in messages[0]

    with caplog.at_level("WARNING", logger=live_module.__name__):
        for n in range(700, 1_800):  # 11 s more: said again while it lasts, every 10 s
            clock.advance(0.01)
            live._on_outsim_datagram(outsim_pack2(n * 10))
    assert len(warnings_of(caplog)) == 2
    assert len(live._buffer) == live._buffer.max_pending
    assert live.unpaired_datagrams == {"OutSim": 1_800 - 1_024, "OutGauge": 0}


def test_the_first_datagram_after_a_pause_is_no_cause_for_alarm(caplog, clock):
    """Back on track after a minute in the garage: a healthy stream, no warning."""
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)
    with caplog.at_level("WARNING", logger=live_module.__name__):
        for episode_start in (0, 100_000, 300_000):
            for n in range(50):
                time_ms = episode_start + n * 10
                clock.advance(0.01)
                assert live._on_outsim_datagram(outsim_pack2(time_ms)) == []
                assert live._on_outgauge_datagram(outgauge_pack(time_ms)) != []
            # LFS sends the last OutSim packet of the stint, then nothing for a while.
            clock.advance(0.01)
            live._on_outsim_datagram(outsim_pack2(episode_start + 500))
            clock.advance(60.0)
    assert warnings_of(caplog) == []


def test_ignored_outsim_is_not_reported_as_missing_or_out_of_step(caplog, clock):
    """A wrong 'OutSim Opts': one explanation, not two that contradict each other."""
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)
    with caplog.at_level("WARNING", logger=live_module.__name__):
        for n in range(600):  # 6 s
            clock.advance(0.01)
            live._on_outsim_datagram(bytes(276))
            live._on_outgauge_datagram(outgauge_pack(n * 10))

    ignored, starved = warnings_of(caplog)
    assert "OutSim: ignored 1 datagram(s)" in ignored and "276 bytes" in ignored
    assert "OutGauge datagram(s) wait for a partner" in starved
    assert "OutSim datagram(s) on port 30000 were ignored" in starved
    assert "never match" not in starved
    assert "no OutSim datagram" not in starved


# ---------------------------------------------------------------------------
# (c) datagrams that cannot be used
# ---------------------------------------------------------------------------


def test_a_datagram_of_unknown_size_is_counted_and_reported(caplog, clock):
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)  # OutSim Opts 1ff
    with caplog.at_level("WARNING", logger=live_module.__name__):
        # LFS configured with "OutSim Opts 1fd" (no ID) sends 276 bytes.
        assert live._on_outsim_datagram(bytes(276)) == []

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
        assert live._on_outgauge_datagram(bytes(100)) == []
    (message,) = warnings_of(caplog)
    assert "OutGauge: ignored 1 datagram(s) on port 30001" in message
    assert "100 bytes" in message and "92 bytes" in message and "96" in message


def test_a_datagram_of_the_right_size_without_the_header_is_reported(caplog, clock):
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)
    with caplog.at_level("WARNING", logger=live_module.__name__):
        assert live._on_outsim_datagram(outsim_pack2(100, header=b"XXXX")) == []
    assert live.ignored_datagrams["OutSim"] == 1
    assert "LFST" in warnings_of(caplog)[0]


def test_basic_outsim_is_still_accepted_next_to_the_extended_layout():
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001)
    assert live._on_outsim_datagram(outsim_pack(100)) == []
    assert live._on_outsim_datagram(outsim_pack2(110)) == []
    assert sorted(live._buffer.pending) == [100, 110]
    assert live._buffer.pending[100].outsim2 is None
    assert live._buffer.pending[110].outsim2 is not None
    assert live.ignored_datagrams["OutSim"] == 0


def test_the_extended_layout_wins_when_its_size_is_also_a_basic_size():
    """Opts 0x0d (header, time, main) is 68 bytes, like basic OutSim with an ID."""
    live = LiveTelemetry(outsim_port=30000, outgauge_port=30001, outsim_opts=0x0D)
    datagram = cstruct(("char[4]", "L F S T", b"LFST"), ("unsigned", "Time", 4321), *OS_MAIN)
    assert len(datagram) == 68

    assert live._on_outsim_datagram(datagram) == []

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
    assert live._on_outsim_datagram(outsim_pack(100)) == []
    assert list(live._buffer.pending) == [100]
    with caplog.at_level("WARNING", logger=live_module.__name__):
        assert live._on_outsim_datagram(outsim_pack2(110)) == []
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


# ---------------------------------------------------------------------------
# Forwarding: LFS sends each stream to one port, the capture shares it
# ---------------------------------------------------------------------------


def _listening() -> socket.socket:
    """A UDP socket on a port the OS picked: the program at the other end."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))
    sock.setblocking(False)
    return sock


def _port(sock: socket.socket) -> int:
    return sock.getsockname()[1]


async def _received(sock: socket.socket, count: int) -> list[bytes]:
    loop = asyncio.get_running_loop()
    return [await asyncio.wait_for(loop.sock_recv(sock, 4096), 5.0) for _ in range(count)]


def _closed_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


async def test_every_datagram_is_forwarded_byte_for_byte_and_the_capture_goes_on():
    """Crew Chief asks for the OutSim port and options this capture uses."""
    crew_chief, dashboard = _listening(), _listening()
    try:
        async with LiveTelemetry(
            outsim_port=0,
            outgauge_port=0,
            forward_outsim=[("127.0.0.1", _port(crew_chief)), ("localhost", _port(dashboard))],
            forward_outgauge=[("127.0.0.1", _port(dashboard))],
        ) as live:
            # The last one has a size this capture cannot use: passed on all the same.
            outsim = [outsim_pack2(1000), outsim_pack2(1010), bytes(276)]
            outgauge = [outgauge_pack(1000), outgauge_pack(1010)]
            send_udp(live.outsim_port, *outsim)
            assert await _received(crew_chief, 3) == outsim
            send_udp(live.outgauge_port, *outgauge)
            got = await _received(dashboard, 5)
            assert got == outsim + outgauge

            samples = live.samples()
            first = await asyncio.wait_for(anext(samples), 5.0)
            second = await asyncio.wait_for(anext(samples), 5.0)
            assert (first.time_ms, second.time_ms) == (1000, 1010)
            assert live.forwarded_datagrams == {"OutSim": 6, "OutGauge": 2}
            assert live.ignored_datagrams == {"OutSim": 1, "OutGauge": 0}
    finally:
        crew_chief.close()
        dashboard.close()


@pytest.mark.parametrize("first", ["the capture", "the other program"])
async def test_a_program_on_the_same_port_hears_a_copy_on_another_loopback_address(first):
    """LFS sends to 127.0.0.1 and Crew Chief gets its copy on 127.0.0.2: no port changes.

    On Windows it listens on every address, as Crew Chief does, next to a
    capture that keeps 127.0.0.1 for itself. It can be opened before or after.
    """
    port = _closed_port()

    def listen() -> socket.socket:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.bind(("0.0.0.0" if sys.platform == "win32" else "127.0.0.2", port))
        sock.setblocking(False)
        return sock

    crew_chief = None if first == "the capture" else listen()
    try:
        async with LiveTelemetry(
            outsim_port=port, outgauge_port=0, forward_outsim=[("127.0.0.2", port)]
        ) as live:
            crew_chief = crew_chief or listen()
            outsim = [outsim_pack2(1000), outsim_pack2(1010)]
            send_udp(port, *outsim)
            send_udp(live.outgauge_port, outgauge_pack(1000), outgauge_pack(1010))
            assert await _received(crew_chief, 2) == outsim
            samples = live.samples()
            got = [(await asyncio.wait_for(anext(samples), 5.0)).time_ms for _ in range(2)]
            assert got == [1000, 1010]
            # Each one went out once: the copies do not come back to the capture.
            assert live.forwarded_datagrams["OutSim"] == 2
    finally:
        if crew_chief is not None:
            crew_chief.close()


async def test_a_capture_on_every_address_hears_the_whole_loopback():
    """With LFS on another PC, a copy to any loopback address would come back."""
    own = _closed_port()
    live = LiveTelemetry(
        bind_host="0.0.0.0", outsim_port=own, outgauge_port=0, forward_outsim=[("127.0.0.2", own)]
    )
    with pytest.raises(ValueError, match=rf"cannot forward OutSim to 127\.0\.0\.2:{own}"):
        await live.start()


async def test_forwarding_does_not_wait_for_insim_and_what_came_before_is_not_recorded():
    """The other program must not go without telemetry while this one shakes hands."""
    other = _listening()
    try:
        async with FakeInSim(answer_isi=lambda req_i: None) as lfs:
            live = LiveTelemetry(
                outsim_port=0,
                outgauge_port=0,
                insim_host="127.0.0.1",
                insim_port=lfs.port,
                forward_outsim=[("127.0.0.1", _port(other))],
            )
            starting = asyncio.ensure_future(live.start())
            try:
                conn = await lfs.connection(0)
                await until(lambda: conn.isi is not None)
                assert not starting.done()
                early = [outsim_pack2(time_ms) for time_ms in range(100, 200, 10)]
                for datagram, time_ms in zip(early, range(100, 200, 10), strict=True):
                    send_udp(live.outsim_port, datagram)
                    send_udp(live.outgauge_port, outgauge_pack(time_ms))
                assert await _received(other, 10) == early  # passed on already

                await conn.send(is_ver(req_i=conn.isi[2]))  # InSim is up at last
                await asyncio.wait_for(starting, 5.0)
                send_udp(live.outsim_port, outsim_pack2(900_000))
                send_udp(live.outgauge_port, outgauge_pack(900_000))
                sample = await asyncio.wait_for(anext(live.samples()), 5.0)
                assert sample.time_ms == 900_000  # not one of the ten of before
                assert live.unpaired_datagrams == {"OutSim": 0, "OutGauge": 0}
            finally:
                await live.stop()
    finally:
        other.close()


async def test_nobody_at_the_other_end_does_not_stop_the_capture():
    async with LiveTelemetry(
        outsim_port=0, outgauge_port=0, forward_outsim=[("127.0.0.1", _closed_port())]
    ) as live:
        samples = live.samples()
        for time_ms in range(1000, 1100, 10):
            send_udp(live.outsim_port, outsim_pack2(time_ms))
            send_udp(live.outgauge_port, outgauge_pack(time_ms))
        got = [(await asyncio.wait_for(anext(samples), 5.0)).time_ms for _ in range(10)]
    assert got == list(range(1000, 1100, 10))


@pytest.mark.parametrize("stream", ["outsim", "outgauge"])
async def test_a_forward_to_a_port_of_the_capture_itself_is_refused(stream):
    """The datagrams would come back to it, and go out again, for ever."""
    own = _closed_port()
    live = LiveTelemetry(
        outsim_port=own if stream == "outsim" else 0,
        outgauge_port=own if stream == "outgauge" else 0,
        forward_outsim=[("127.0.0.1", own)],
    )
    with pytest.raises(ValueError, match=f"cannot forward OutSim to 127.0.0.1:{own}"):
        await live.start()
    # Nothing is left open: the port can be taken again.
    open_udp_listener("127.0.0.1", own).close()


async def test_a_forward_address_that_does_not_exist_is_a_clear_error():
    live = LiveTelemetry(
        outsim_port=0, outgauge_port=0, forward_outgauge=[("no-such-host.invalid", 30000)]
    )
    with pytest.raises(ValueError, match=r"cannot forward OutGauge to no-such-host\.invalid:30000"):
        await live.start()


def test_the_cli_takes_forward_addresses():
    from lfs_telemetry.cli._common import _add_lfs_flags, forward_target

    assert forward_target("30000") == ("127.0.0.1", 30000)
    assert forward_target("192.168.1.20:4123") == ("192.168.1.20", 4123)
    assert forward_target(" pit-wall:30000 ") == ("pit-wall", 30000)
    for wrong in ("", "abc", "127.0.0.1:", "127.0.0.1:0", "70000"):
        with pytest.raises(argparse.ArgumentTypeError):
            forward_target(wrong)

    parser = argparse.ArgumentParser()
    _add_lfs_flags(parser)
    args = parser.parse_args(["--forward-outsim", "30000", "--forward-outsim", "10.0.0.2:31000"])
    assert args.forward_outsim == [("127.0.0.1", 30000), ("10.0.0.2", 31000)]
    assert args.forward_outgauge is None
    assert parser.parse_args([]).forward_outsim is None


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


async def test_a_waiting_capture_survives_a_local_close_before_the_first_reply():
    def answer(req_i):
        return "close" if len(lfs.connections) == 1 else [is_ver(req_i=req_i)]

    async with FakeInSim(answer_isi=answer) as lfs:
        live = LiveTelemetry(
            0, 0, insim_host="127.0.0.1", insim_port=lfs.port, insim_connect_retry_interval_s=0.01
        )
        await asyncio.wait_for(live.start(), 5)
        try:
            assert len(lfs.connections) == 2
            assert lfs.connections[0].closed.is_set()
            assert live.race_context.connected
            send_udp(live.outsim_port, outsim_pack2(1000))
            send_udp(live.outgauge_port, outgauge_pack(1000))
            sample = await asyncio.wait_for(anext(live.samples()), 5)
            assert sample.time_ms == 1000 and sample.context.connected
        finally:
            await live.stop()


@pytest.mark.parametrize(
    ("host", "password", "interval", "reply", "attempts"),
    [
        ("127.0.0.1", "", 0.01, "close", 3),
        ("localhost", "", 0.01, "reset", 3),
        ("127.0.0.1", "", 0, "close", 1),
        ("127.0.0.1", "configured", 0.01, "close", 1),
        ("remote.invalid", "", 0.01, "close", 1),
        ("127.0.0.1", "", 0.01, [is_tiny(TINY["TINY_CLOSE"]), "close"], 1),
        ("127.0.0.1", "", 0.01, [is_ver(insim_ver=9)], 1),
        ("127.0.0.1", "", 0.01, [bytes(8)], 1),
        ("127.0.0.1", "", 0.01, [is_ver()[:1], "close"], 1),
    ],
)
async def test_initial_handshake_retry_limits(
    monkeypatch, host, password, interval, reply, attempts
):
    async with FakeInSim(answer_isi=lambda _req: None if reply == "reset" else reply) as lfs:
        # Exercise the remote policy with the same loopback fake and no DNS.
        open_local = asyncio.open_connection

        async def open_fake(_host, port):
            reader, writer = await open_local("127.0.0.1", port)
            if reply == "reset":
                reader.set_exception(ConnectionResetError())
            return reader, writer

        monkeypatch.setattr(asyncio, "open_connection", open_fake)
        live = LiveTelemetry(
            0,
            0,
            bind_host="127.0.0.1",
            insim_host=host,
            insim_port=lfs.port,
            insim_admin_password=password,
            insim_connect_retry_interval_s=interval,
        )
        with pytest.raises(InSimHandshakeError):
            await asyncio.wait_for(live.start(), 5)
        await lfs.connection(attempts - 1)  # a simulated reset can precede the server callback
        assert len(lfs.connections) == attempts
        open_udp_listener("127.0.0.1", live.outsim_port).close()
        open_udp_listener("127.0.0.1", live.outgauge_port).close()


async def test_cancelling_a_local_handshake_retry_releases_the_ports(caplog):
    async with FakeInSim(answer_isi=lambda _req: "close") as lfs:
        live = LiveTelemetry(
            0, 0, insim_host="127.0.0.1", insim_port=lfs.port, insim_connect_retry_interval_s=30
        )
        starting = asyncio.create_task(live.start())
        await until(lambda: starting.done() or "before its first reply" in caplog.text)
        starting.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(starting, 2)
        assert len(lfs.connections) == 1
        open_udp_listener("127.0.0.1", live.outsim_port).close()
        open_udp_listener("127.0.0.1", live.outgauge_port).close()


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


async def test_a_stall_of_the_consumer_loses_no_sample():
    """The capture loop blocks for most of a second each time it writes a lap."""
    count, period_s = 120, 0.005
    times = [10_000 + n * 10 for n in range(count)]
    async with LiveTelemetry(outsim_port=0, outgauge_port=0) as live:
        ports = (live.outsim_port, live.outgauge_port)

        def send_all() -> None:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
                for time_ms in times:
                    sender.sendto(outsim_pack2(time_ms), ("127.0.0.1", ports[0]))
                    sender.sendto(outgauge_pack(time_ms), ("127.0.0.1", ports[1]))
                    time.sleep(period_s)

        sender_thread = threading.Thread(target=send_all)
        sender_thread.start()
        received = []
        try:
            async for sample in live.samples():
                received.append(sample.time_ms)
                if len(received) == 1:
                    time.sleep(0.4)  # noqa: ASYNC251 - the point: a blocked event loop
                if sample.time_ms == times[-1]:
                    break
        finally:
            sender_thread.join()

    assert received == times  # every one, in order
    assert live.unpaired_datagrams == {"OutSim": 0, "OutGauge": 0}


# ---------------------------------------------------------------------------
# Nothing arrives at all
# ---------------------------------------------------------------------------


@pytest.fixture
def quick_watchdog(monkeypatch):
    monkeypatch.setattr(live_module, "_SILENCE_CHECK_S", 0.02)
    monkeypatch.setattr(live_module, "_SILENT_AFTER_S", 0.08)


def silence_warnings(caplog) -> list[str]:
    return [
        m for m in warnings_of(caplog) if "nothing received" in m or "no OutSim / OutGauge" in m
    ]


async def test_without_insim_total_silence_is_reported_once(caplog, quick_watchdog):
    with caplog.at_level("WARNING", logger=live_module.__name__):
        async with LiveTelemetry(outsim_port=0, outgauge_port=0) as live:
            await until(lambda: silence_warnings(caplog))
            await asyncio.sleep(0.3)  # it does not repeat itself
            (message,) = silence_warnings(caplog)
            assert f"nothing received on 127.0.0.1 (OutSim port {live.outsim_port}" in message
            assert "'OutSim Mode' and 'OutGauge Mode' must be 1 or 2" in message
            assert "internal view" in message


async def test_datagrams_that_arrive_keep_the_watchdog_quiet(caplog, quick_watchdog):
    with caplog.at_level("WARNING", logger=live_module.__name__):
        async with LiveTelemetry(outsim_port=0, outgauge_port=0) as live:
            for n in range(20):
                send_udp(live.outsim_port, outsim_pack2(n * 10))
                send_udp(live.outgauge_port, outgauge_pack(n * 10))
                await asyncio.sleep(0.02)
            # Without InSim a later silence (the garage) is not known to be wrong.
            await asyncio.sleep(0.3)
    assert silence_warnings(caplog) == []


@pytest.mark.parametrize(
    ("flags", "in_game_cam", "expected"),
    [
        (1, 3, True),  # ISS_GAME, VIEW_DRIVER: LFS must be sending
        (1, 4, True),  # VIEW_CUSTOM
        (1, 0, False),  # VIEW_FOLLOW: an external view, nothing is sent
        (1 | 4, 3, False),  # ISS_PAUSED
        (1 | 2, 3, False),  # ISS_REPLAY
        (1 | 8, 3, False),  # ISS_SHIFTU: free view
        (256, 3, False),  # ISS_FRONT_END: the entry screen
    ],
)
async def test_with_insim_silence_is_reported_only_when_lfs_should_be_sending(
    caplog, quick_watchdog, flags, in_game_cam, expected
):
    on_tiny = {
        TINY["TINY_SST"]: lambda req_i: [
            is_sta(req_i=req_i, view_plid=1, flags=flags, in_game_cam=in_game_cam)
        ],
        TINY["TINY_NPL"]: lambda req_i: [is_npl(1, req_i=req_i)],
    }
    async with FakeInSim(on_tiny=on_tiny) as lfs:
        live = LiveTelemetry(
            outsim_port=0, outgauge_port=0, insim_host="127.0.0.1", insim_port=lfs.port
        )
        with caplog.at_level("WARNING", logger=live_module.__name__):
            async with live:
                ctx = live.race_context
                await until(lambda: ctx.state_flags == flags and 1 in ctx.players)
                if expected:
                    await until(lambda: silence_warnings(caplog))
                await asyncio.sleep(0.3)
    messages = silence_warnings(caplog)
    assert len(messages) == (1 if expected else 0)
    if expected:
        assert "InSim shows the car on track in an internal view" in messages[0]
        assert "--bind-host 0.0.0.0" in messages[0]
