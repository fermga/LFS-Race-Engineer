"""Live UDP/TCP ingestion for OutSim, OutGauge and (optional) InSim.

:class:`LiveTelemetry` listens on two UDP ports (OutSim + OutGauge) and,
optionally, runs a TCP InSim client. Packets are decoded, fused by LFS
time_ms (each OutSim packet with the OutGauge packet current at its time
stamp), and yielded through an asyncio queue for downstream nodal analysis.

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
from collections import deque
from collections.abc import AsyncIterator, Coroutine, Sequence
from dataclasses import dataclass, field
from typing import Any

from .constants import (
    INSIM_DEFAULT_PORT,
    OUTGAUGE_DEFAULT_PORT,
    OUTSIM_DEFAULT_PORT,
)
from .protocol.insim import InSimClient, InSimHandshakeError, RaceContext
from .protocol.packets import (
    ISS_FRONT_END,
    ISS_GAME,
    ISS_PAUSED,
    ISS_REPLAY,
    ISS_SHIFTU,
    OSO_ALL,
    OUTGAUGE_SIZE,
    OUTGAUGE_SIZE_WITH_ID,
    OUTSIM_SIZE,
    OUTSIM_SIZE_WITH_ID,
    PTYPE_REMOTE,
    VIEW_CUSTOM,
    VIEW_DRIVER,
    OutGaugePacket,
    OutSimPack2,
    OutSimPacket,
    hlvc_name,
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
# A pause this long between two datagrams means LFS had stopped sending (the
# garage, a pause, an external view) and has started again.
_STREAM_GAP_S = 1.0
# Longest time between two OutGauge packets taken as the period of the stream
# ('OutGauge Delay' 100); anything longer is a pause.
_MAX_PERIOD_MS = 1000
# How often the listener checks that datagrams arrive at all, and how long
# their absence must last, while LFS should be sending, before it says so.
_SILENCE_CHECK_S = 5.0
_SILENT_AFTER_S = 15.0


def _port_in_use(exc: OSError) -> bool:
    """Whether a ``bind()`` error means that somebody else holds the port."""
    if exc.errno == errno.EADDRINUSE:
        return True
    # Windows: WSAEADDRINUSE (10048), and WSAEACCES (10013) when the other
    # socket holds the port exclusively or on every address. Python reports
    # the latter as errno EACCES, so it has to be told by its Windows code.
    return getattr(exc, "winerror", None) in (10048, 10013)


def _telemetry_expected(context: RaceContext) -> bool:
    """Whether LFS, by what InSim says, is sending OutSim / OutGauge now.

    InSim.txt: "The user's car in multiplayer or the viewed car in single
    player or single player replay can output data to an external program
    while in VIEW_DRIVER or VIEW_CUSTOM". Replays and pauses are left out:
    whether anything is sent then depends on settings InSim does not show.
    """
    flags = context.state_flags
    if not context.connected or flags is None or not flags & ISS_GAME:
        return False
    if flags & (ISS_REPLAY | ISS_PAUSED | ISS_SHIFTU | ISS_FRONT_END):
        return False
    if context.in_game_cam not in (VIEW_DRIVER, VIEW_CUSTOM):
        return False
    plid = context.view_player_id
    player = context.players.get(plid) if plid is not None else None
    if player is None or player.player_type & PTYPE_REMOTE:
        return False
    return plid not in context.tele_pits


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
        if _port_in_use(exc):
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


@dataclass(frozen=True, slots=True)
class ContextSnapshot:
    """The InSim facts that go with one sample, as they were when it arrived.

    A :class:`RaceContext` changes with every InSim packet; this is a frozen
    copy of the part of it that is recorded with the telemetry (the ``ctx_*``
    columns of the CSV). Consecutive samples share one snapshot until
    something in it changes, so comparing two snapshots with ``is`` tells
    whether the context moved between two samples.

    Everything named ``view_*`` is about the viewed car, the one the
    telemetry comes from. The two counts are of that car only.
    """

    #: ``RaceContext.session_generation``: changes on a race (re)start and
    #: on a reconnection, when the laps known so far are gone.
    session_generation: int = 0
    #: ``False`` while the InSim connection is down (the rest is then the
    #: last state seen).
    connected: bool = False
    track: str | None = None
    weather: int | None = None
    wind: int | None = None
    race_in_progress: int | None = None
    race_laps: int | None = None
    qual_minutes: int | None = None
    lfs_version: str | None = None
    view_plid: int | None = None
    view_car: str | None = None
    #: Laps completed by the viewed car (IS_LAP packets seen for it).
    view_lap_count: int = 0
    view_last_lap_ms: int | None = None
    #: Last time seen at split 1, 2 and 3.
    view_last_split_ms: tuple[int | None, int | None, int | None] = (None, None, None)
    view_last_hlv_code: int | None = None
    view_last_hlv_speed_ms: float | None = None
    view_handicap_mass_kg: int | None = None
    view_handicap_t_res: int | None = None
    view_tyre_compounds: tuple[int, ...] | None = None
    #: Objects hit (IS_OBH) and pit stops (IS_PIT / IS_PSF) of the viewed car.
    view_obh_count: int = 0
    view_pit_stop_count: int = 0
    #: In-memory ownership at sample arrival. A reused player ID may
    #: belong to a different driver when the live snapshot is published.
    view_local_driver: bool = False

    @property
    def view_last_hlv_name(self) -> str | None:
        code = self.view_last_hlv_code
        return hlvc_name(code) if code is not None else None


def _count_for(log: Any, plid: int | None) -> int:
    """Entries of an event log that belong to ``plid``."""
    if plid is None:
        return 0
    return sum(1 for entry in log if entry.player_id == plid)


def snapshot_context(ctx: RaceContext) -> ContextSnapshot:
    """Freeze the recorded part of ``ctx`` as it is now."""
    plid = ctx.view_player_id
    return _snapshot_with_counts(
        ctx, _count_for(ctx.obh_events, plid), _count_for(ctx.pit_stops, plid)
    )


class _ContextSnapshots:
    """Hands out one :class:`ContextSnapshot` per state of a context.

    Called for every sample (100 times a second), so it must be cheap: the
    snapshot is a couple of dozen look-ups, and the two event counts, which
    mean walking logs of up to two thousand entries, are only redone when a
    log or the viewed car changed.
    """

    def __init__(self) -> None:
        self._last: ContextSnapshot | None = None
        # What the counts were made from. The logs only grow at the end
        # (and lose their oldest entry once full), so the length and the
        # newest entry identify their content. The entry itself is kept,
        # not its id: an id can be given to a new object.
        self._counted_for: tuple[int | None, int, object, int, object] | None = None
        self._counts = (0, 0)

    def take(self, ctx: RaceContext) -> ContextSnapshot:
        """The snapshot of ``ctx`` now; the previous object if nothing changed."""
        plid = ctx.view_player_id
        obh, pits = ctx.obh_events, ctx.pit_stops
        state = (plid, len(obh), obh[-1] if obh else None, len(pits), pits[-1] if pits else None)
        seen = self._counted_for
        if seen is None or not (
            state[0] == seen[0]
            and state[1] == seen[1]
            and state[2] is seen[2]
            and state[3] == seen[3]
            and state[4] is seen[4]
        ):
            self._counted_for = state
            self._counts = (_count_for(obh, plid), _count_for(pits, plid))
        fresh = _snapshot_with_counts(ctx, *self._counts)
        if self._last is None or fresh != self._last:
            self._last = fresh
        return self._last


def _snapshot_with_counts(ctx: RaceContext, obh_count: int, pit_count: int) -> ContextSnapshot:
    plid = ctx.view_player_id
    player = ctx.players.get(plid) if plid is not None else None
    splits = ctx.last_split_ms.get(plid, {}) if plid is not None else {}
    hlv = ctx.last_hlv.get(plid) if plid is not None else None
    return ContextSnapshot(
        session_generation=ctx.session_generation,
        connected=ctx.connected,
        track=ctx.track,
        weather=ctx.weather,
        wind=ctx.wind,
        race_in_progress=ctx.race_in_progress,
        race_laps=ctx.race_laps,
        qual_minutes=ctx.qual_minutes,
        lfs_version=ctx.lfs_version,
        view_plid=plid,
        view_car=player.car_name if player is not None else None,
        view_lap_count=ctx.lap_count.get(plid, 0) if plid is not None else 0,
        view_last_lap_ms=ctx.last_lap_ms.get(plid) if plid is not None else None,
        view_last_split_ms=(splits.get(1), splits.get(2), splits.get(3)),
        view_last_hlv_code=hlv.hlvc if hlv is not None else None,
        view_last_hlv_speed_ms=hlv.car_speed_ms if hlv is not None else None,
        view_handicap_mass_kg=player.handicap_mass_kg if player is not None else None,
        view_handicap_t_res=player.handicap_t_res if player is not None else None,
        view_tyre_compounds=tuple(player.tyres) if player is not None else None,
        view_obh_count=obh_count,
        view_pit_stop_count=pit_count,
        view_local_driver=ctx.viewing_local_driver,
    )


@dataclass(slots=True)
class TelemetrySample:
    """Fused snapshot of physics + dashboard at a given LFS time.

    ``outsim2`` is set when the OutSim sender uses extended ``OutSim Opts``
    (recommended ``1ff`` for full 280-byte packets). When present it carries
    real per-wheel telemetry (vertical load, slip ratio, slip angle,
    susp deflect, steer torque, lap distance) which the observables layer
    will prefer over quasi-static estimates.

    A capture with InSim attaches the race state twice:

    * ``context`` is the state *at this sample*: an immutable
      :class:`ContextSnapshot`. It is what gets recorded, and what anything
      that looks at more than one sample must use.
    * ``race_context`` is the *live* :class:`RaceContext` of the InSim
      client, the same object for every sample: it keeps changing after
      the sample was made. Use it for what is not in the snapshot (the
      other cars, the event logs) at the moment the sample is received.
    """

    time_ms: int
    outsim: OutSimPacket | None = None
    outgauge: OutGaugePacket | None = None
    outsim2: OutSimPack2 | None = None
    race_context: RaceContext | None = None
    context: ContextSnapshot | None = None

    @property
    def is_complete(self) -> bool:
        return self.outsim is not None and self.outgauge is not None

    @property
    def recorded_context(self) -> ContextSnapshot | None:
        """The context to record with this sample.

        The snapshot taken when the sample arrived; for a sample that was
        put together by hand with only a ``race_context``, the state of
        that context now.
        """
        if self.context is not None:
            return self.context
        if self.race_context is not None:
            return snapshot_context(self.race_context)
        return None


@dataclass(slots=True)
class _PendingByTime:
    """Join buffer that pairs OutSim and OutGauge packets by LFS ``time_ms``.

    LFS sends each stream on a timer of its own. With equal ``Delay`` both
    tick at the same rate, but not always on the same milliseconds: a real
    LFS 0.8D, with the car first seen from outside, sent OutGauge at
    ...920, ...930 and OutSim at ...913, ...923 for the whole session.
    Pairing equal time stamps only, such a session gave no sample at all.

    So a sample is an OutSim packet with the OutGauge packet that was
    current at that instant: the newest one stamped at or before it, and
    less than one OutGauge period before it. Each OutGauge packet is used
    once, so with ``OutGauge Delay`` twice ``OutSim Delay`` every other
    OutSim packet has a partner, and a lost OutGauge datagram costs one
    sample and never pairs a stale reading.

    An OutSim packet waits until its partner is known: at once when an
    OutGauge packet has its very time stamp, or is the newest received and
    the next one is due after the OutSim packet; otherwise when OutGauge
    has moved past it. The comparison is with the other stream, not with
    the order of arrival, because the two sockets are not read in step.
    After a stall of the consumer (writing a lap to disk takes most of a
    second) one stream can deliver its whole backlog before the other
    delivers anything, and all of it must be kept for the partners that
    follow.

    When a stream is missing altogether (OutGauge switched off, a wrong
    port, an external view, where LFS sends OutGauge only) nothing ever
    moves past the waiting packets, and ``max_pending`` bounds each side
    instead, oldest dropped first. It holds the backlog of a ten second
    stall at 100 Hz; a missing stream then costs about 3 MB, not a gigabyte
    per hour. What is dropped is counted in ``unpaired_outsim`` /
    ``unpaired_outgauge``.
    """

    # A stream whose clock steps back by more than this has restarted.
    window_ms: int = 50
    max_pending: int = 1024
    # Packets dropped without ever being part of a sample, per stream.
    unpaired_outsim: int = 0
    unpaired_outgauge: int = 0
    # OutSim packets whose partner is not known yet, and OutGauge packets
    # not used yet. Each in arrival order, which is time order.
    _outsim: deque[TelemetrySample] = field(default_factory=deque)
    _outgauge: deque[OutGaugePacket] = field(default_factory=deque)
    # Time stamp of the last packet of each stream.
    _last_outsim_ms: int | None = None
    _last_outgauge_ms: int | None = None
    # Milliseconds between two OutGauge packets, once two have been seen.
    _outgauge_period_ms: int | None = None

    @property
    def last_outsim_ms(self) -> int | None:
        """Time stamp of the last OutSim packet taken."""
        return self._last_outsim_ms

    @property
    def last_outgauge_ms(self) -> int | None:
        """Time stamp of the last OutGauge packet taken."""
        return self._last_outgauge_ms

    @property
    def pending(self) -> dict[int, TelemetrySample]:
        """Every waiting packet by time stamp (a copy, for inspection)."""
        waiting = {
            pkt.time_ms: TelemetrySample(pkt.time_ms, outgauge=pkt) for pkt in self._outgauge
        }
        waiting.update((sample.time_ms, sample) for sample in self._outsim)
        return waiting

    def __len__(self) -> int:
        return len(self._outsim) + len(self._outgauge)

    def add_outsim(self, pkt: OutSimPacket) -> list[TelemetrySample]:
        return self._add_outsim(pkt, None)

    def add_outsim2(self, pkt: OutSimPack2, basic: OutSimPacket) -> list[TelemetrySample]:
        return self._add_outsim(basic, pkt)

    def _add_outsim(self, basic: OutSimPacket, pkt2: OutSimPack2 | None) -> list[TelemetrySample]:
        """Take an OutSim packet; return the samples that are now complete."""
        time_ms = basic.time_ms
        if self._went_back(self._last_outsim_ms, time_ms):
            self._drop_old_clock(time_ms)
        self._last_outsim_ms = time_ms
        waiting = self._outsim
        while waiting and waiting[-1].time_ms >= time_ms:  # the same stamp again, or a step back
            waiting.pop()
            self.unpaired_outsim += 1
        waiting.append(TelemetrySample(time_ms, outsim=basic, outsim2=pkt2))
        return self._pair()

    def add_outgauge(self, pkt: OutGaugePacket) -> list[TelemetrySample]:
        """Take an OutGauge packet; return the samples that are now complete."""
        time_ms = pkt.time_ms
        last_ms = self._last_outgauge_ms
        if self._went_back(last_ms, time_ms):
            self._drop_old_clock(time_ms)
        elif last_ms is not None and 0 < time_ms - last_ms <= _MAX_PERIOD_MS:
            self._outgauge_period_ms = time_ms - last_ms
        self._last_outgauge_ms = time_ms
        unused = self._outgauge
        while unused and unused[-1].time_ms >= time_ms:
            unused.pop()
            self.unpaired_outgauge += 1
        unused.append(pkt)
        return self._pair()

    def clear(self) -> None:
        """Forget what is waiting (it is not counted as unpaired)."""
        self._outsim.clear()
        self._outgauge.clear()
        self._last_outsim_ms = None
        self._last_outgauge_ms = None
        self._outgauge_period_ms = None

    def _pair(self) -> list[TelemetrySample]:
        """Complete every waiting OutSim packet whose partner is now known."""
        done: list[TelemetrySample] = []
        waiting, unused = self._outsim, self._outgauge
        period = self._outgauge_period_ms
        while waiting:
            sample = waiting[0]
            time_ms = sample.time_ms
            # The OutGauge packet current at time_ms is the newest one at or
            # before it. The ones before that were not used and never will be.
            while len(unused) > 1 and unused[1].time_ms <= time_ms:
                unused.popleft()
                self.unpaired_outgauge += 1
            if not unused:
                break  # nothing to say yet: OutGauge has not come this far
            gauge = unused[0]
            age = time_ms - gauge.time_ms
            if age < 0:
                # OutGauge is already past this packet and had nothing for it.
                waiting.popleft()
                self.unpaired_outsim += 1
            elif age == 0 or (period is not None and age < period):
                # Its very stamp, or less than a period before it: the next
                # OutGauge packet, if not here yet, is due after time_ms.
                waiting.popleft()
                unused.popleft()
                sample.outgauge = gauge
                done.append(sample)
            elif period is None and len(unused) == 1:
                break  # the second OutGauge packet will tell the period
            else:
                # Too old to be the reading of this instant (a lost datagram,
                # a stream that stopped): of no use to this packet or to a
                # later one. Whether OutGauge has passed time_ms is seen on
                # the next turn of the loop.
                unused.popleft()
                self.unpaired_outgauge += 1
        self.unpaired_outsim += self._cap(waiting)
        self.unpaired_outgauge += self._cap(unused)
        return done

    def _went_back(self, last_ms: int | None, time_ms: int) -> bool:
        """Whether a stream's clock restarted (a new session, a wrap at 2**32).

        A packet that is merely late or out of order is a few milliseconds
        behind the one before; more than the window behind is a new clock.
        """
        return last_ms is not None and last_ms - time_ms > self.window_ms

    def _drop_old_clock(self, time_ms: int) -> None:
        """Drop what waits with a time stamp ahead of a restarted clock.

        Those packets belong to the old clock. Their partners will never
        come, and left in place they would be paired with packets of the new
        clock when it reaches the same value.
        """
        limit = time_ms + self.window_ms
        waiting, unused = self._outsim, self._outgauge
        while waiting and waiting[-1].time_ms > limit:
            waiting.pop()
            self.unpaired_outsim += 1
        while unused and unused[-1].time_ms > limit:
            unused.pop()
            self.unpaired_outgauge += 1

    def _cap(self, side: deque[Any]) -> int:
        """Keep ``side`` within ``max_pending``, oldest dropped first."""
        dropped = 0
        while len(side) > self.max_pending:
            side.popleft()
            dropped += 1
        return dropped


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

    ``forward_outsim`` and ``forward_outgauge`` are ``(host, port)``
    addresses that get a copy of every datagram of that stream, byte for
    byte and whatever the capture makes of it. LFS sends each stream to one
    port only, so this is how another program (Crew Chief, which asks for
    the same OutSim port and options as this capture; a dashboard; a motion
    rig) gets the telemetry while the capture runs. With a forward the
    copies go out from the moment the ports are bound, also while the
    capture still waits for InSim.

    Whatever keeps samples from being produced is logged as a warning, at
    most every 10 s: datagrams of a size that cannot be decoded
    (``ignored_datagrams``), datagrams that arrive without ever pairing
    (``unpaired_datagrams``), and no datagram at all while LFS should be
    sending.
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
        forward_outsim: Sequence[tuple[str, int]] = (),
        forward_outgauge: Sequence[tuple[str, int]] = (),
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
        # Where a copy of every datagram goes, per stream, and how many went.
        self._forward: dict[str, list[tuple[str, int]]] = {
            "OutSim": [(str(host), int(port)) for host, port in forward_outsim],
            "OutGauge": [(str(host), int(port)) for host, port in forward_outgauge],
        }
        self.forwarded_datagrams: dict[str, int] = {"OutSim": 0, "OutGauge": 0}
        self._forward_sock: socket.socket | None = None
        self._forward_failing = False
        # Datagrams become samples; false while they are only passed on (a
        # capture with a forward that still waits for InSim).
        self._accepting = True
        # ``None`` in the queue wakes a consumer up to tell it of a failure.
        self._queue: asyncio.Queue[TelemetrySample | None] = asyncio.Queue(queue_size)
        self._buffer = _PendingByTime(window_ms=join_window_ms)
        self._tasks: list[asyncio.Task[None]] = []
        self._sockets: list[socket.socket] = []
        self._insim: InSimClient | None = None
        self._snapshots = _ContextSnapshots()
        self._failure: BaseException | None = None
        # Bookkeeping of the rate-limited warnings (monotonic clock).
        self._ignored_unreported: dict[str, int] = {"OutSim": 0, "OutGauge": 0}
        self._last_ignored_warning: dict[str, float] = {}
        self._started_t = 0.0
        self._last_datagram_t: float | None = None
        # A run of datagrams that gave no sample: when it began and what came
        # in it. A fused sample ends it, and so does a pause in the arrivals.
        self._run_started_t: float | None = None
        self._run_usable: dict[str, int] = {"OutSim": 0, "OutGauge": 0}
        self._run_ignored: dict[str, int] = {"OutSim": 0, "OutGauge": 0}
        self._last_starved_warning_t: float | None = None

    @property
    def race_context(self) -> RaceContext | None:
        return self._insim.context if self._insim is not None else None

    @property
    def unpaired_datagrams(self) -> dict[str, int]:
        """Datagrams dropped because their partner never came, per stream."""
        return {
            "OutSim": self._buffer.unpaired_outsim,
            "OutGauge": self._buffer.unpaired_outgauge,
        }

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
        forwarding = self._open_forward()
        if forwarding:
            # Pass the datagrams on from now: the program at the other end
            # must not wait for this capture's InSim connection.
            self._accepting = False
            self._spawn(self._read_outsim(outsim_sock), "OutSim reader")
            self._spawn(self._read_outgauge(outgauge_sock), "OutGauge reader")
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
            await self._start_insim(self._insim)
        if not forwarding:
            stale = _drain(outsim_sock) + _drain(outgauge_sock)
            if stale:
                _LOG.info(
                    "[udp] discarded %d datagram(s) received before the capture started", stale
                )
        self._buffer.clear()
        self._started_t = time.monotonic()
        self._accepting = True
        if not forwarding:
            self._spawn(self._read_outsim(outsim_sock), "OutSim reader")
            self._spawn(self._read_outgauge(outgauge_sock), "OutGauge reader")
        self._spawn(self._watch_silence(), "silence watchdog")
        if self._insim is not None:
            self._spawn(self._insim.wait_closed(), "InSim client")

    async def _start_insim(self, client: InSimClient) -> None:
        """Allow two brief startup disconnects when waiting for local LFS."""
        interval = self.insim_connect_retry_interval_s
        local = default_bind_host(self.insim_host) == "127.0.0.1"
        retries = 2 if interval > 0 and local and not self.insim_admin_password else 0
        while True:
            try:
                await client.start()
                return
            except InSimHandshakeError as exc:
                if not retries or not exc.closed_before_reply:
                    raise
                # The client already closed this socket. No packet reached
                # its context, so starting again cannot carry stale state.
                retries -= 1
                _LOG.warning(
                    "[insim] local LFS disconnected before its first reply. Retrying in %g s.",
                    interval,
                )
                await asyncio.sleep(interval)

    async def stop(self) -> None:
        tasks, self._tasks = self._tasks, []
        pending = {task for task in tasks if not task.done()}
        while pending:  # cancel until they have ended: see InSimClient.stop()
            for task in pending:
                task.cancel()
            _, pending = await asyncio.wait(pending, timeout=1.0)
        sockets, self._sockets = self._sockets, []
        for sock in sockets:
            sock.close()
        self._forward_sock = None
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
            self._pass_on("OutSim", data)
            if not self._accepting:
                continue
            for sample in self._on_outsim_datagram(data):
                await self._emit(sample)

    async def _read_outgauge(self, sock: socket.socket) -> None:
        loop = asyncio.get_running_loop()
        while True:
            data = await loop.sock_recv(sock, _RECV_SIZE)
            self._pass_on("OutGauge", data)
            if not self._accepting:
                continue
            for sample in self._on_outgauge_datagram(data):
                await self._emit(sample)

    # -- forwarding ---------------------------------------------------------

    def _open_forward(self) -> bool:
        """Check the forward addresses and open the socket; whether there are any.

        An address that is this capture's own port would send every datagram
        back to it, for ever: refused, with the address in the message. A
        capture on 127.0.0.1 does not hear the rest of the loopback, so the
        same port on another of its addresses is another program's.
        """
        if not any(self._forward.values()):
            return False
        own = {self.outsim_port, self.outgauge_port}
        bound = socket.gethostbyname(self.bind_host)
        for stream, targets in self._forward.items():
            resolved: list[tuple[str, int]] = []
            for host, port in targets:
                if not 1 <= port <= 65535:
                    raise ValueError(f"cannot forward {stream} to {host}:{port}: not a UDP port")
                try:
                    address = socket.gethostbyname(host)
                except OSError as exc:
                    raise ValueError(f"cannot forward {stream} to {host}:{port}: {exc}") from exc
                everywhere = bound == "0.0.0.0" and ipaddress.ip_address(address).is_loopback
                if (address == bound or everywhere) and port in own:
                    raise ValueError(
                        f"cannot forward {stream} to {host}:{port}: that is a port this "
                        "capture listens on, and the datagrams would come back to it"
                    )
                resolved.append((address, port))
            self._forward[stream] = resolved
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setblocking(False)
        self._forward_sock = sock
        self._sockets.append(sock)
        for stream, targets in self._forward.items():
            if targets:
                _LOG.info(
                    "[udp] forwarding %s to %s",
                    stream,
                    ", ".join(f"{host}:{port}" for host, port in targets),
                )
        return True

    def _pass_on(self, stream: str, data: bytes) -> None:
        """Send a copy of ``data`` to the forward addresses of ``stream``."""
        sock = self._forward_sock
        if sock is None:
            return
        for target in self._forward[stream]:
            try:
                sock.sendto(data, target)
            except OSError as exc:
                # Nobody listening there is no error for UDP; anything else
                # (no route, a full buffer) is said once and the capture goes on.
                if not self._forward_failing:
                    self._forward_failing = True
                    _LOG.warning("[udp] could not forward %s to %s:%d: %s", stream, *target, exc)
            else:
                self.forwarded_datagrams[stream] += 1

    async def _emit(self, sample: TelemetrySample) -> None:
        if self._insim is not None:
            sample.race_context = self._insim.context
            # Frozen here, on arrival: the consumer may read the sample
            # later, when the context has moved on.
            sample.context = self._snapshots.take(self._insim.context)
        self._end_run()
        await self._queue.put(sample)

    def _arrived(self) -> float:
        """Note the arrival of a datagram, usable or not; return the time."""
        now = time.monotonic()
        last = self._last_datagram_t
        if last is not None and now - last > _STREAM_GAP_S:
            # LFS is sending again after a pause: what did not pair before
            # it says nothing about now.
            self._end_run()
        self._last_datagram_t = now
        return now

    def _end_run(self) -> None:
        self._run_started_t = None
        for counts in (self._run_usable, self._run_ignored):
            counts["OutSim"] = counts["OutGauge"] = 0

    def _on_outsim_datagram(self, data: bytes) -> list[TelemetrySample]:
        """Decode one OutSim datagram; return the fused samples it completes."""
        size = len(data)
        now = self._arrived()
        # The extended layout first: with Opts such as 0x0d or 0x0e it is 68
        # bytes long, like a basic packet with an ID, but laid out differently.
        if self.outsim_opts and size == self.outsim2_size:
            try:
                pkt2 = OutSimPack2.parse(data, self.outsim_opts)
            except ValueError as exc:
                self._ignore("OutSim", size, str(exc))
                return []
            basic = _outsim2_to_basic(pkt2)
            if basic is None:  # ruled out by the check in __init__
                self._ignore("OutSim", size, "no time stamp or main block")
                return []
            samples = self._buffer.add_outsim2(pkt2, basic)
        elif size in (OUTSIM_SIZE, OUTSIM_SIZE_WITH_ID):
            samples = self._buffer.add_outsim(OutSimPacket.parse(data))
        else:
            self._ignore("OutSim", size)
            return []
        self._run_usable["OutSim"] += 1
        if not samples:
            self._check_starved(now)
        return samples

    def _on_outgauge_datagram(self, data: bytes) -> list[TelemetrySample]:
        """Decode one OutGauge datagram; return the fused samples it completes."""
        size = len(data)
        now = self._arrived()
        if size not in (OUTGAUGE_SIZE, OUTGAUGE_SIZE_WITH_ID):
            self._ignore("OutGauge", size)
            return []
        samples = self._buffer.add_outgauge(OutGaugePacket.parse(data))
        self._run_usable["OutGauge"] += 1
        if not samples:
            self._check_starved(now)
        return samples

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
        self._run_ignored[stream] += 1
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

    def _check_starved(self, now: float) -> None:
        """Say so when datagrams keep arriving but none can be paired.

        The usual cause is one stream missing altogether (OutGauge Mode 0,
        or a different port in cfg.txt), which used to give an empty capture
        with no hint of why. What counts is how long datagrams have been
        arriving without a sample, not how long ago the last sample was:
        after a pause in the garage the first datagram is no cause for alarm.
        """
        if self._run_started_t is None:
            self._run_started_t = now
            return
        waited_s = now - self._run_started_t
        if waited_s < _STARVED_AFTER_S:
            return
        last_warning = self._last_starved_warning_t
        if last_warning is not None and now - last_warning < _WARN_INTERVAL_S:
            return
        self._last_starved_warning_t = now
        _LOG.warning(
            "[udp] datagrams have been arriving for %.0f s without a single sample: %s",
            waited_s,
            self._starved_detail(),
        )

    def _starved_detail(self) -> str:
        usable, ignored = self._run_usable, self._run_ignored
        ports = {"OutSim": self.outsim_port, "OutGauge": self.outgauge_port}
        for missing, present in (("OutGauge", "OutSim"), ("OutSim", "OutGauge")):
            if usable[missing]:
                continue
            if ignored[missing]:
                return (
                    f"{usable[present]} {present} datagram(s) wait for a partner, but all "
                    f"{ignored[missing]} {missing} datagram(s) on port {ports[missing]} were "
                    "ignored (see the warning about them)"
                )
            hint = f"check '{missing} Mode', '{missing} IP' and '{missing} Port' in cfg.txt"
            if missing == "OutSim":
                # Seen with LFS 0.8D: from an external view OutGauge goes on
                # and OutSim stops.
                hint = (
                    "LFS sends OutSim only while the car is seen from the driver's view or "
                    f"a custom view (V changes the view in LFS); if it is, {hint}"
                )
            return (
                f"{usable[present]} {present} datagram(s) arrived on port {ports[present]} but "
                f"no {missing} datagram on port {ports[missing]}: {hint}"
            )
        return (
            f"{usable['OutSim']} OutSim and {usable['OutGauge']} OutGauge datagram(s) arrived "
            "but their time stamps never line up (the last ones: OutSim "
            f"{self._buffer.last_outsim_ms} ms, OutGauge {self._buffer.last_outgauge_ms} ms): "
            "are both sent by the same LFS?"
        )

    async def _watch_silence(self) -> None:
        """Say so when LFS should be sending and nothing arrives at all.

        The checks above can only speak when datagrams come. When none does
        (OutSim / OutGauge Mode 0, another IP or port in cfg.txt, or LFS
        sending to an address this listener is not bound to) the capture
        would stay empty without a word. With InSim the listener knows when
        the car is on track in an internal view, which is when LFS sends;
        without InSim it can only note that nothing came since the start.
        Said once per silence: datagrams arriving re-arm it.
        """
        expected_since: float | None = None
        reported = False
        where = (
            f"{self.bind_host} (OutSim port {self.outsim_port}, OutGauge port {self.outgauge_port})"
        )
        settings = (
            "in cfg.txt 'OutSim Mode' and 'OutGauge Mode' must be 1 or 2, and 'OutSim IP' / "
            "'OutGauge IP' and the two ports must point here"
        )
        while True:
            await asyncio.sleep(_SILENCE_CHECK_S)
            now = time.monotonic()
            last = self._last_datagram_t
            if last is not None and now - last < _SILENT_AFTER_S:
                expected_since, reported = None, False
                continue
            if reported:
                continue
            context = self._insim.context if self._insim is not None else None
            if context is None:
                if last is not None or now - self._started_t < _SILENT_AFTER_S:
                    continue  # they did arrive once: the settings are right
                reported = True
                _LOG.warning(
                    "[udp] nothing received on %s in the first %.0f s. LFS sends only while "
                    "you drive in an internal view; %s.",
                    where,
                    now - self._started_t,
                    settings,
                )
                continue
            if not _telemetry_expected(context):
                expected_since = None
                continue
            if expected_since is None:
                expected_since = now
            if now - expected_since < _SILENT_AFTER_S:
                continue
            reported = True
            _LOG.warning(
                "[udp] InSim shows the car on track in an internal view, but no OutSim / "
                "OutGauge datagram has arrived on %s for %.0f s: %s. If LFS sends to another "
                "address of this machine, listen on all of them (--bind-host 0.0.0.0).",
                where,
                now - expected_since,
                settings,
            )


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
    "ContextSnapshot",
    "LiveTelemetry",
    "TelemetrySample",
    "UdpPortInUseError",
    "default_bind_host",
    "open_udp_listener",
    "snapshot_context",
]
