"""Live UDP/TCP ingestion for OutSim, OutGauge and (optional) InSim.

:class:`LiveTelemetry` listens on two UDP ports (OutSim + OutGauge) and,
optionally, runs a TCP InSim client. Packets are decoded, fused by LFS
time_ms, and yielded through an asyncio queue for downstream nodal analysis.

The OutSim listener tells the wire formats apart by datagram size:

* extended ``OutSimPack2`` (size given by the ``OutSim Opts`` flags, 280
  bytes for ``1ff``) → :class:`OutSimPack2` (real per-wheel forces, slip and
  steer torque);
* basic OutSim (64 bytes, 68 with an ID), what LFS sends with
  ``OutSim Opts 0`` → :class:`OutSimPacket`.

When extended packets arrive we also derive a basic OutSim snapshot from
them so the downstream pipeline keeps working unchanged. A datagram of any
other size is counted and reported: it almost always means that ``OutSim
Opts`` in ``cfg.txt`` differs from the options the listener was given.
"""

from __future__ import annotations

import asyncio
import contextlib
import errno
import ipaddress
import logging
import socket
import sys
import time
from collections.abc import AsyncIterator, Coroutine
from dataclasses import dataclass, field
from typing import Any

from .constants import (
    INSIM_DEFAULT_PORT,
    OUTGAUGE_DEFAULT_PORT,
    OUTSIM_DEFAULT_PORT,
)
from .protocol.insim import InSimClient, RaceContext
from .protocol.packets import (
    OSO_ALL,
    OUTGAUGE_SIZE,
    OUTGAUGE_SIZE_WITH_ID,
    OUTSIM_SIZE,
    OUTSIM_SIZE_WITH_ID,
    OutGaugePacket,
    OutSimPack2,
    OutSimPacket,
    outsim2_size,
)
from .protocol.packets_outsim import OSO_MAIN, OSO_TIME

_LOG = logging.getLogger(__name__)

# Receive buffer asked of the OS for each UDP socket. The Windows default
# (64 KiB) holds about two seconds of 280-byte OutSim packets at 100 Hz, and
# the consumer can stall for longer than that while it writes a lap to disk;
# what does not fit in the buffer is lost.
_RCVBUF_BYTES = 1 << 20
# Largest UDP payload. Reading with less would truncate a bigger datagram,
# which is an error on Windows; no LFS packet comes near it.
_RECV_SIZE = 65535
# Datagrams thrown away, at most, when the listeners start.
_DRAIN_LIMIT = 100_000
# Seconds between two warnings about the same recurring problem.
_WARN_INTERVAL_S = 10.0
# Seconds of datagrams arriving without a single fused sample before the
# listener says so.
_STARVED_AFTER_S = 5.0
# LFS time going back by more than this (ms) is a new clock, not a late packet.
_TIME_REWIND_MS = 1000

# bind() errors that mean "somebody else has this port".
_IN_USE_ERRNOS = frozenset(
    code
    for code in (
        errno.EADDRINUSE,
        getattr(errno, "WSAEADDRINUSE", None),
        # Windows answers "access denied" when the other socket holds the
        # port exclusively, and for ports in a range reserved by the system.
        getattr(errno, "WSAEACCES", None),
    )
    if code is not None
)


class UdpPortInUseError(OSError):
    """A UDP port the listener needs is held by another program."""


def open_udp_listener(host: str, port: int, purpose: str = "UDP") -> socket.socket:
    """Bind a non-blocking UDP socket that nobody else can share.

    ``purpose`` ("OutSim", "OutGauge") only serves the error message.
    Raises :class:`UdpPortInUseError`, naming the port, when it is taken.

    On Windows ``SO_REUSEADDR`` does not mean what it means elsewhere: it
    lets a second socket bind a UDP port that is already bound, after which
    it is undefined which of the two receives a datagram. Two captures
    started that way both ran, and one of them recorded nothing without a
    word. ``SO_EXCLUSIVEADDRUSE`` is the opposite: the port is ours alone
    and a second bind fails. Elsewhere a plain bind already is exclusive
    for unicast UDP, so no option is set.
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        if sys.platform == "win32":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        with contextlib.suppress(OSError):  # the OS may clamp or refuse it
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, _RCVBUF_BYTES)
        sock.bind((host, port))
        sock.setblocking(False)
    except OSError as exc:
        sock.close()
        if exc.errno in _IN_USE_ERRNOS:
            failure: OSError = UdpPortInUseError(
                f"UDP port {port} ({purpose}) on {host} is already in use: is another "
                f"capture, or another program that listens to {purpose}, running? ({exc})"
            )
        else:
            failure = OSError(f"cannot listen for {purpose} on UDP {host}:{port}: {exc}")
        failure.errno = exc.errno
        raise failure from exc
    return sock


def default_bind_host(insim_host: str | None) -> str:
    """Where to listen when the caller does not say.

    LFS sends OutSim and OutGauge to the address written in its ``cfg.txt``.
    With LFS on this machine that is ``127.0.0.1``, and listening only there
    keeps the ports closed to the network (and Windows Firewall silent).
    When InSim points at another machine, LFS runs there and its datagrams
    arrive over the network: only then every interface is listened on.
    """
    if insim_host is None or insim_host.strip().lower() in ("", "localhost"):
        return "127.0.0.1"
    try:
        remote = not ipaddress.ip_address(insim_host.strip()).is_loopback
    except ValueError:
        remote = True  # a host name other than "localhost": another machine
    return "0.0.0.0" if remote else "127.0.0.1"


def _drain(sock: socket.socket) -> int:
    """Throw away the datagrams queued on a non-blocking socket."""
    dropped = 0
    while dropped < _DRAIN_LIMIT:
        try:
            sock.recv(_RECV_SIZE)
        except OSError:  # BlockingIOError: the queue is empty
            break
        dropped += 1
    return dropped


@dataclass(slots=True)
class TelemetrySample:
    """Fused snapshot of physics + dashboard at a given LFS time.

    ``outsim2`` is set when the OutSim sender uses extended ``OutSim Opts``
    (recommended ``1ff`` for full 280-byte packets). When present it carries
    real per-wheel telemetry (vertical load, slip ratio, slip angle,
    susp deflect, steer torque, lap distance) which the observables layer
    will prefer over quasi-static estimates.

    ``race_context`` is a *live reference* to the InSim client's
    :class:`RaceContext`; it mutates as new InSim packets arrive. Snapshot
    fields (track, weather, view player, last lap, etc.) at consumption
    time if you need a stable copy.
    """

    time_ms: int
    outsim: OutSimPacket | None = None
    outgauge: OutGaugePacket | None = None
    outsim2: OutSimPack2 | None = None
    race_context: RaceContext | None = None

    @property
    def is_complete(self) -> bool:
        return self.outsim is not None and self.outgauge is not None


@dataclass(slots=True)
class _PendingByTime:
    """Join buffer that pairs OutSim and OutGauge packets by LFS ``time_ms``.

    A packet waits here until the packet of the other stream with the same
    time stamp arrives. It waits for ``window_ms`` of LFS time at most,
    measured against the newest time stamp seen on either stream, and the
    buffer never holds more than ``max_pending`` packets. A stream that
    never comes (OutGauge switched off, a wrong port) therefore costs a few
    kilobytes, not a gigabyte per hour, and is counted in ``unpaired_*``.
    """

    window_ms: int = 50
    max_pending: int = 64
    pending: dict[int, TelemetrySample] = field(default_factory=dict)
    # Packets dropped without ever meeting their partner, per stream.
    unpaired_outsim: int = 0
    unpaired_outgauge: int = 0
    _newest_ms: int | None = None

    def add_outsim(self, pkt: OutSimPacket) -> TelemetrySample | None:
        sample = self._slot(pkt.time_ms)
        sample.outsim = pkt
        return self._release(sample)

    def add_outsim2(self, pkt: OutSimPack2, basic: OutSimPacket) -> TelemetrySample | None:
        sample = self._slot(basic.time_ms)
        sample.outsim = basic
        sample.outsim2 = pkt
        return self._release(sample)

    def add_outgauge(self, pkt: OutGaugePacket) -> TelemetrySample | None:
        sample = self._slot(pkt.time_ms)
        sample.outgauge = pkt
        return self._release(sample)

    def clear(self) -> None:
        """Forget what is waiting (it is not counted as unpaired)."""
        self.pending.clear()
        self._newest_ms = None

    def _slot(self, time_ms: int) -> TelemetrySample:
        newest = self._newest_ms
        if newest is None or time_ms > newest:
            self._newest_ms = time_ms
        elif newest - time_ms > _TIME_REWIND_MS:
            # LFS time went back: a new session, a replay rewound, or the
            # counter wrapped. What is waiting belongs to the old clock and
            # can never be paired.
            self._drop(list(self.pending))
            self._newest_ms = time_ms
        sample = self.pending.get(time_ms)
        if sample is None:
            sample = self.pending[time_ms] = TelemetrySample(time_ms)
        return sample

    def _release(self, sample: TelemetrySample) -> TelemetrySample | None:
        complete = sample.is_complete
        if complete:
            self.pending.pop(sample.time_ms, None)
        # Evict on every packet, not only when a pair completes: when one
        # stream is missing no pair ever does.
        self._evict()
        return sample if complete else None

    def _evict(self) -> None:
        newest = self._newest_ms
        if newest is None or not self.pending:
            return
        cutoff = newest - self.window_ms
        doomed = [t for t in self.pending if t < cutoff]
        excess = len(self.pending) - len(doomed) - self.max_pending
        if excess > 0:
            doomed.extend(sorted(t for t in self.pending if t >= cutoff)[:excess])
        self._drop(doomed)

    def _drop(self, times: list[int]) -> None:
        for t in times:
            sample = self.pending.pop(t, None)
            if sample is None:
                continue
            if sample.outsim is not None:
                self.unpaired_outsim += 1
            else:
                self.unpaired_outgauge += 1


class LiveTelemetry:
    """Async producer of :class:`TelemetrySample` values from live LFS UDP.

    ``bind_host`` is the local address the two UDP ports are bound to. Left
    as ``None`` it is chosen by :func:`default_bind_host`: ``127.0.0.1``,
    unless ``insim_host`` names another machine, in which case LFS runs
    there and every interface is listened on. Pass ``"0.0.0.0"`` to capture
    from a remote LFS without InSim, or an interface address to pick one.

    Ports may be 0 to let the OS choose; ``outsim_port`` and
    ``outgauge_port`` hold the real numbers once :meth:`start` has bound
    them.

    Background failures are not swallowed: :meth:`samples` raises the error
    of a UDP reader that stopped, or of an InSim client that had to give up
    (:class:`~lfs_telemetry.telemetry.protocol.insim.InSimVersionError`
    after a reconnection). A lost InSim connection is not such a failure:
    the client reconnects and ``race_context.connected`` tells the state.
    """

    def __init__(
        self,
        outsim_port: int = OUTSIM_DEFAULT_PORT,
        outgauge_port: int = OUTGAUGE_DEFAULT_PORT,
        bind_host: str | None = None,
        queue_size: int = 1024,
        join_window_ms: int = 50,
        *,
        outsim_opts: int = OSO_ALL,
        insim_host: str | None = None,
        insim_port: int = INSIM_DEFAULT_PORT,
        insim_admin_password: str = "",
        insim_request_mci: bool = False,
        insim_mci_interval_ms: int = 100,
        insim_connect_retry_interval_s: float = 0.0,
    ) -> None:
        self.outsim_opts = int(outsim_opts)
        if self.outsim_opts and not (self.outsim_opts & OSO_TIME and self.outsim_opts & OSO_MAIN):
            # Without the time stamp nothing can be paired with OutGauge, and
            # without the main block there is no position or velocity: such
            # packets would all be dropped, with nothing recorded.
            raise ValueError(
                f"OutSim Opts 0x{self.outsim_opts:x} cannot be captured: it must include "
                f"OSO_TIME (0x{OSO_TIME:x}) and OSO_MAIN (0x{OSO_MAIN:x}); use 0x1ff for everything"
            )
        self.outsim_port = outsim_port
        self.outgauge_port = outgauge_port
        self.bind_host = bind_host if bind_host is not None else default_bind_host(insim_host)
        self.outsim2_size = outsim2_size(self.outsim_opts)
        self.insim_host = insim_host
        self.insim_port = insim_port
        self.insim_admin_password = insim_admin_password
        self.insim_request_mci = insim_request_mci
        self.insim_mci_interval_ms = insim_mci_interval_ms
        self.insim_connect_retry_interval_s = float(insim_connect_retry_interval_s)
        # Datagrams that could not be used, per stream, since start().
        self.ignored_datagrams: dict[str, int] = {"OutSim": 0, "OutGauge": 0}
        # ``None`` in the queue wakes a consumer up to tell it of a failure.
        self._queue: asyncio.Queue[TelemetrySample | None] = asyncio.Queue(queue_size)
        self._buffer = _PendingByTime(window_ms=join_window_ms)
        self._tasks: list[asyncio.Task[None]] = []
        self._sockets: list[socket.socket] = []
        self._insim: InSimClient | None = None
        self._failure: BaseException | None = None
        # Bookkeeping of the rate-limited warnings.
        self._ignored_unreported: dict[str, int] = {"OutSim": 0, "OutGauge": 0}
        self._last_ignored_warning: dict[str, float] = {}
        self._received_since_sample: dict[str, int] = {"OutSim": 0, "OutGauge": 0}
        # When the last sample was fused (or, before the first one, when the
        # listeners started), on the monotonic clock.
        self._last_sample_t: float | None = None
        self._last_starved_warning_t: float | None = None

    @property
    def race_context(self) -> RaceContext | None:
        return self._insim.context if self._insim is not None else None

    # -- lifecycle ----------------------------------------------------------

    async def start(self) -> None:
        """Bind the UDP ports, connect InSim if asked to, then start reading.

        The ports are bound first, so a port that is taken fails at once
        (:class:`UdpPortInUseError`) and stays ours while InSim, which may
        wait for LFS for a long time, connects. Reading starts only after
        that, and whatever LFS sent in the meantime is thrown away: the
        consumer's first sample is a current one, not a backlog from minutes
        ago. If anything fails, everything opened so far is closed again.
        """
        try:
            await self._start()
        except BaseException:
            await self.stop()
            raise

    async def _start(self) -> None:
        outsim_sock = open_udp_listener(self.bind_host, self.outsim_port, "OutSim")
        self._sockets.append(outsim_sock)
        self.outsim_port = outsim_sock.getsockname()[1]
        outgauge_sock = open_udp_listener(self.bind_host, self.outgauge_port, "OutGauge")
        self._sockets.append(outgauge_sock)
        self.outgauge_port = outgauge_sock.getsockname()[1]
        _LOG.info(
            "[udp] listening on %s: OutSim port %d, OutGauge port %d",
            self.bind_host,
            self.outsim_port,
            self.outgauge_port,
        )
        if self.insim_host is not None:
            self._insim = InSimClient(
                host=self.insim_host,
                port=self.insim_port,
                admin_password=self.insim_admin_password,
                request_hlv=True,
                request_mci=self.insim_request_mci,
                mci_interval_ms=self.insim_mci_interval_ms,
                connect_retry_interval_s=self.insim_connect_retry_interval_s,
            )
            await self._insim.start()
        stale = _drain(outsim_sock) + _drain(outgauge_sock)
        if stale:
            _LOG.info("[udp] discarded %d datagram(s) received before the capture started", stale)
        self._buffer.clear()
        self._last_sample_t = time.monotonic()
        self._spawn(self._read_outsim(outsim_sock), "OutSim reader")
        self._spawn(self._read_outgauge(outgauge_sock), "OutGauge reader")
        if self._insim is not None:
            self._spawn(self._insim.wait_closed(), "InSim client")

    async def stop(self) -> None:
        tasks, self._tasks = self._tasks, []
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.wait(tasks)
        sockets, self._sockets = self._sockets, []
        for sock in sockets:
            sock.close()
        insim, self._insim = self._insim, None
        if insim is not None:
            await insim.stop()

    async def __aenter__(self) -> LiveTelemetry:
        await self.start()
        return self

    async def __aexit__(self, *exc) -> None:
        await self.stop()

    # -- consumption --------------------------------------------------------

    async def samples(self) -> AsyncIterator[TelemetrySample]:
        """Yield fused samples as they become available.

        Raises the error that stopped a background task (see the class
        docstring), after the samples that were queued before it. Once that
        has happened nothing more is produced: every later call raises the
        same error again.
        """
        while True:
            if self._failure is not None and self._queue.empty():
                raise self._failure
            sample = await self._queue.get()
            if sample is None:  # the wake-up call of _on_task_done
                assert self._failure is not None
                raise self._failure
            yield sample

    # -- internals ----------------------------------------------------------

    def _spawn(self, coro: Coroutine[Any, Any, None], name: str) -> None:
        task = asyncio.get_running_loop().create_task(coro, name=name)
        task.add_done_callback(self._on_task_done)
        self._tasks.append(task)

    def _on_task_done(self, task: asyncio.Task[None]) -> None:
        """A background task ended: if it failed, the consumer must know."""
        if task.cancelled():
            return
        error = task.exception()
        if error is None:
            return  # the InSim watcher, when reconnection is switched off
        _LOG.error("[live] %s stopped: %s: %s", task.get_name(), type(error).__name__, error)
        if self._failure is not None:
            return
        self._failure = error
        # Half a pipeline produces nothing useful: stop the rest, so that
        # samples() ends with the error instead of trickling on or hanging.
        for other in self._tasks:
            if not other.done():
                other.cancel()
        # Wake a consumer blocked in samples(), making room if the queue is full.
        if self._queue.full():
            with contextlib.suppress(asyncio.QueueEmpty):
                self._queue.get_nowait()
        with contextlib.suppress(asyncio.QueueFull):
            self._queue.put_nowait(None)

    async def _read_outsim(self, sock: socket.socket) -> None:
        loop = asyncio.get_running_loop()
        while True:
            data = await loop.sock_recv(sock, _RECV_SIZE)
            sample = self._on_outsim_datagram(data)
            if sample is not None:
                await self._emit(sample)

    async def _read_outgauge(self, sock: socket.socket) -> None:
        loop = asyncio.get_running_loop()
        while True:
            data = await loop.sock_recv(sock, _RECV_SIZE)
            sample = self._on_outgauge_datagram(data)
            if sample is not None:
                await self._emit(sample)

    async def _emit(self, sample: TelemetrySample) -> None:
        if self._insim is not None:
            sample.race_context = self._insim.context
        self._last_sample_t = time.monotonic()
        self._received_since_sample["OutSim"] = 0
        self._received_since_sample["OutGauge"] = 0
        await self._queue.put(sample)

    def _on_outsim_datagram(self, data: bytes) -> TelemetrySample | None:
        """Decode one OutSim datagram; return the fused sample it completes."""
        size = len(data)
        self._received_since_sample["OutSim"] += 1
        sample: TelemetrySample | None = None
        # The extended layout first: with Opts such as 0x0d or 0x0e it is 68
        # bytes long, like a basic packet with an ID, but laid out differently.
        if self.outsim_opts and size == self.outsim2_size:
            try:
                pkt2 = OutSimPack2.parse(data, self.outsim_opts)
            except ValueError as exc:
                self._ignore("OutSim", size, str(exc))
                return None
            basic = _outsim2_to_basic(pkt2)
            if basic is None:  # ruled out by the check in __init__
                self._ignore("OutSim", size, "no time stamp or main block")
                return None
            sample = self._buffer.add_outsim2(pkt2, basic)
        elif size in (OUTSIM_SIZE, OUTSIM_SIZE_WITH_ID):
            sample = self._buffer.add_outsim(OutSimPacket.parse(data))
        else:
            self._ignore("OutSim", size)
            return None
        if sample is None:
            self._check_starved()
        return sample

    def _on_outgauge_datagram(self, data: bytes) -> TelemetrySample | None:
        """Decode one OutGauge datagram; return the fused sample it completes."""
        size = len(data)
        self._received_since_sample["OutGauge"] += 1
        if size not in (OUTGAUGE_SIZE, OUTGAUGE_SIZE_WITH_ID):
            self._ignore("OutGauge", size)
            return None
        sample = self._buffer.add_outgauge(OutGaugePacket.parse(data))
        if sample is None:
            self._check_starved()
        return sample

    def _expected_sizes(self, stream: str) -> str:
        if stream == "OutGauge":
            return f"{OUTGAUGE_SIZE} bytes, or {OUTGAUGE_SIZE_WITH_ID} with an OutGauge ID"
        basic = (
            f"{OUTSIM_SIZE} bytes, or {OUTSIM_SIZE_WITH_ID} with an OutSim ID, for OutSim Opts 0"
        )
        if not self.outsim_opts:
            return basic
        return f"{self.outsim2_size} bytes for OutSim Opts {self.outsim_opts:x} ({basic})"

    def _ignore(self, stream: str, size: int, reason: str = "") -> None:
        """Count a datagram that cannot be used and say so, every 10 s at most.

        Dropped in silence, a wrong ``OutSim Opts`` gave a capture with no
        samples and no explanation.
        """
        self.ignored_datagrams[stream] += 1
        self._ignored_unreported[stream] += 1
        now = time.monotonic()
        last = self._last_ignored_warning.get(stream)
        if last is not None and now - last < _WARN_INTERVAL_S:
            return
        self._last_ignored_warning[stream] = now
        count, self._ignored_unreported[stream] = self._ignored_unreported[stream], 0
        port = self.outsim_port if stream == "OutSim" else self.outgauge_port
        hint = (
            "'OutSim Opts' in cfg.txt must be the value the capture was given (--outsim-opts)"
            if stream == "OutSim"
            else "is something else sending to this port?"
        )
        _LOG.warning(
            "[udp] %s: ignored %d datagram(s) on port %d, the last one of %d bytes%s. "
            "Expected %s: %s",
            stream,
            count,
            port,
            size,
            f" ({reason})" if reason else "",
            self._expected_sizes(stream),
            hint,
        )

    def _check_starved(self) -> None:
        """Say so when datagrams keep arriving but none can be paired.

        The usual cause is one stream missing altogether (OutGauge Mode 0,
        or a different port in cfg.txt), which used to give an empty capture
        with no hint of why.
        """
        now = time.monotonic()
        if self._last_sample_t is None:
            self._last_sample_t = now
        quiet_s = now - self._last_sample_t
        last_warning = self._last_starved_warning_t
        if quiet_s < _STARVED_AFTER_S:
            return
        if last_warning is not None and now - last_warning < _WARN_INTERVAL_S:
            return
        self._last_starved_warning_t = now
        outsim_n = self._received_since_sample["OutSim"]
        outgauge_n = self._received_since_sample["OutGauge"]
        if outgauge_n == 0:
            detail = (
                f"{outsim_n} OutSim datagram(s) arrived on port {self.outsim_port} but no OutGauge "
                f"datagram on port {self.outgauge_port}: check 'OutGauge Mode', 'OutGauge IP' "
                "and 'OutGauge Port' in cfg.txt"
            )
        elif outsim_n == 0:
            detail = (
                f"{outgauge_n} OutGauge datagram(s) arrived on port {self.outgauge_port} but no "
                f"OutSim datagram on port {self.outsim_port}: check 'OutSim Mode', 'OutSim IP' "
                "and 'OutSim Port' in cfg.txt"
            )
        else:
            detail = (
                f"{outsim_n} OutSim and {outgauge_n} OutGauge datagram(s) arrived but their time "
                "stamps never match: 'OutSim Delay' and 'OutGauge Delay' in cfg.txt must be equal"
            )
        _LOG.warning("[udp] no sample for %.0f s: %s", quiet_s, detail)


def _outsim2_to_basic(pkt2: OutSimPack2) -> OutSimPacket | None:
    """Project an :class:`OutSimPack2` into the legacy :class:`OutSimPacket`.

    Returns ``None`` if the extended packet does not include the OSO_TIME or
    OSO_MAIN sections (those carry the basic-OutSim payload).
    """
    if pkt2.time_ms is None or pkt2.ang_vel is None:
        return None
    return OutSimPacket(
        time_ms=pkt2.time_ms,
        ang_vel=pkt2.ang_vel,
        heading=pkt2.heading or 0.0,
        pitch=pkt2.pitch or 0.0,
        roll=pkt2.roll or 0.0,
        accel=pkt2.accel or (0.0, 0.0, 0.0),
        vel=pkt2.vel or (0.0, 0.0, 0.0),
        pos=pkt2.pos or (0.0, 0.0, 0.0),
        packet_id=pkt2.packet_id,
    )


__all__ = [
    "LiveTelemetry",
    "TelemetrySample",
    "UdpPortInUseError",
    "default_bind_host",
    "open_udp_listener",
]
