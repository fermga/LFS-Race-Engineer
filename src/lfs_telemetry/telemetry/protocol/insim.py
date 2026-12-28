"""Async InSim TCP client.

Connects to an LFS instance over TCP, sends an IS_ISI, checks the IS_VER
answer, dispatches incoming packets to typed dataclasses and accumulates a
:class:`RaceContext` that the rest of the pipeline can read. The context has
no locks: it is updated and read on the event-loop thread only, so do not
touch it from another thread.

Usage::

    async with InSimClient(host="127.0.0.1", port=29999) as client:
        print(client.context.lfs_version, client.context.track)
        async for event in client.events():
            if isinstance(event, InSimNewPlayer):
                print(client.context.snapshot())

LFS InSim notes (INSIM_VERSION 10):

* Each TCP packet starts with a single ``Size`` byte holding the packet
  size divided by 4 (since InSim 9; it was the size in bytes before).
* LFS closes a connection it has not heard from for 70 s. The client asks
  for the current state every 5 s, which also keeps the link alive, and
  answers the keep-alive ``TINY_NONE`` that LFS sends every 30 s.
* LFS closes the connection when it exits, on ``/insim=0`` and when it
  leaves a host. The client notices, flags the context as disconnected
  (``RaceContext.connected``), and reconnects with a growing delay; the
  context starts again from nothing when the connection is back
  (``RaceContext.session_generation`` changes).
"""

from __future__ import annotations

import asyncio
import dataclasses
import ipaddress
import itertools
import logging
import re
import secrets
import socket
import struct
import time
from collections import defaultdict, deque
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from typing import Any

from ..clocks import EvenTimes
from ..constants import INSIM_DEFAULT_PORT, SPEED_MS_TO_KMH, timed_ms
from ..lap_averages import PACE_LAPS
from .follow_shot import shot_packet
from .packets import (
    CAMERA_KEEP,
    CCI_BLUE,
    CCI_LAG,
    CCI_OOB,
    CCI_RETIRED,
    CCI_YELLOW,
    CIM_NORMAL,
    HLVC_WALL,
    INSIM_VERSION,
    ISF_CON,
    ISF_HLV,
    ISF_LOCAL,
    ISF_MCI,
    ISF_OBH,
    ISP_CCH,
    ISP_CIM,
    ISP_CNL,
    ISP_CON,
    ISP_CPR,
    ISP_CSC,
    ISP_FIN,
    ISP_FLG,
    ISP_HLV,
    ISP_LAP,
    ISP_MAL,
    ISP_MCI,
    ISP_MST,
    ISP_NCN,
    ISP_NLP,
    ISP_NPL,
    ISP_OBH,
    ISP_PEN,
    ISP_PFL,
    ISP_PIT,
    ISP_PLA,
    ISP_PLL,
    ISP_PLP,
    ISP_PSF,
    ISP_RES,
    ISP_RIP,
    ISP_RST,
    ISP_SFP,
    ISP_SLC,
    ISP_SMALL,
    ISP_SPX,
    ISP_STA,
    ISP_TINY,
    ISP_TOC,
    ISP_VER,
    ISS_DIALOG,
    ISS_FRONT_END,
    ISS_GAME,
    ISS_MULTI,
    ISS_PAUSED,
    ISS_REPLAY,
    ISS_SHIFTU,
    ISS_SHIFTU_NO_OPT,
    ISS_SHOW_2D,
    ISS_TEXT_ENTRY,
    ISS_VIEW_OVERRIDE,
    NRM_NORMAL,
    NRM_WHEEL_DAMAGE,
    NRM_WHEEL_TEMPS,
    OWN_SHOTS,
    PIF_INPITS,
    PITLANE_EXIT,
    PTYPE_AI,
    PTYPE_REMOTE,
    REPLAY_SPEEDS,
    SHOT_TRACK,
    SPECTATOR_HUD_MODES,
    TINY_CLOSE,
    TINY_CLR,
    TINY_MCI,
    TINY_MPE,
    TINY_NCN,
    TINY_NONE,
    TINY_NPL,
    TINY_REN,
    TINY_RIP,
    TINY_RST,
    TINY_SST,
    TINY_VTC,
    VIEW_ANOTHER,
    VIEW_CUSTOM,
    VIEW_FOLLOW,
    CompCar,
    InSimCameraChange,
    InSimCarContact,
    InSimCarStateChanged,
    InSimConnectionLeft,
    InSimConnPlayerRename,
    InSimFinish,
    InSimFlag,
    InSimHotLapValid,
    InSimInterfaceMode,
    InSimLap,
    InSimMCI,
    InSimModsAllowed,
    InSimNewConnection,
    InSimNewPlayer,
    InSimNodeLap,
    InSimObjectHit,
    InSimPenalty,
    InSimPit,
    InSimPitLane,
    InSimPitStopFinish,
    InSimPlayerFlags,
    InSimPlayerLeaves,
    InSimPlayerTelepit,
    InSimRaceStart,
    InSimReplayInfo,
    InSimResult,
    InSimSelectedCar,
    InSimSmall,
    InSimSplit,
    InSimState,
    InSimTakeOverCar,
    InSimTiny,
    InSimVersion,
    InSimVoteAction,
    build_cpp_packet,
    build_isi_packet,
    build_replay_packet,
    build_replay_skins_packet,
    build_scc_packet,
    build_tiny_packet,
    decode_pit_work,
    pit_repair_zones,
)
from .track_shot import TrackCameras, track_cameras

_LOG = logging.getLogger(__name__)

# Period at which we re-request IS_STA via TINY_SST. LFS does send IS_STA
# spontaneously on state changes (track / weather / race start) but a
# dropped packet or a session change while we were briefly disconnected
# would otherwise leave ``RaceContext.track`` stale forever, which is
# exactly the symptom users see when the radar / racing line keep
# showing the previous track. A small periodic refresh is the simplest
# robust fix and matches what helicorsa / Detect&Monitor do. It also keeps
# the connection alive: LFS drops a client it has not heard from for 70 s.
_STATE_REFRESH_INTERVAL_S = 5.0
_CAMERA_TOKENS = itertools.count(1)  # distinguish sessions even across new clients
# A new capture process can publish to the same still-open observer. Use a
# fresh starting point and leave plenty of headroom for JS safe integers.
_ENTRY_IDS = itertools.count(1 + secrets.randbits(42))
_NCN_REMOTE = 1 << 2  # IS_NCN.Flags
# ReqI of every request we send. LFS echoes it in the answer, which is how
# an answer is told from a spontaneous packet of the same type; with ReqI 0
# LFS prints "InSim : TINY_xxx with no ReqI" on screen.
_REQ_I = 1
_SKINS_REQ_I = 2
_VERIFY_MPR = 3
_VERIFY_MENU = 4
_PLAYBACK_VERIFY_S = 0.5
_PLAYBACK_TIMEOUT_S = 90.0  # a backward search may replay the whole race
_SPEED_SETTLES_S = 0.25  # an IS_STA this close to /rt may predate it
_PIT_VERIFY_S = 2.0
_PIT_REPLY_S = 0.35
_PIT_FENCE = 73
_ISP_MSO = 11
_RIP_NOT_REPLAY = 4
_PIT_LINE = re.compile(r"/pitins (?:cancel|[a-z][a-z0-9_]* (?:[+-]?= )?[a-zA-Z0-9_+.-]+)")
_PIT_REPLY = re.compile(
    rb"(?:fuel (?:[0-9]{1,2}|100)|tyres (?:[0-9]{1,2}|100|always|never)"
    rb"|(?:repair|symmetric) (?:yes|no)"
    rb"|[fr]tyre (?:r[1-4]|normal|super|hybrid|knobbly)"
    rb"|[fr]pressure(?:_[lr])? [0-9]{1,3}(?:[.,][0-9]{1,3})? (?:bar|kpa|psi)"
    rb"|[fr](?:wing|camber(?:_[lr])?) [+-]?[0-9]{1,3}(?:[.,][0-9]{1,3})?)",
    re.IGNORECASE,
)
# Entries kept by each rolling event log of the context, and events buffered
# for a consumer of :meth:`InSimClient.events`. Both drop their oldest entry
# when full, so memory stays flat however long the session lasts.
_EVENT_LOG_MAX = 2048
_EVENT_QUEUE_MAX = 2048
# A car missing from IS_MCI for this long has left the track.
_MCI_STALE_S = 2.0
# A car slower than this (m/s) is still in its place on the grid. LFS drops the
# cars onto the road when a race starts, and they read about 1 m/s.
_GRID_SPEED_MS = 3.0
_INCIDENT_HOLD_S = 5.0
_REPAIRED_HOLD_S = 6.0
# With nothing received for this long the connection is taken for dead even
# though TCP has not said so (LFS on another machine that vanished from the
# network). It is the limit LFS applies to its own clients ("If InSim does
# not receive a packet for 70 seconds, it will close your connection"). A
# healthy LFS answers our state request every 5 s and sends a keep-alive
# every 30 s; a much shorter limit could take a long track load, during
# which LFS answers nothing, for a dead link and throw the session away.
SILENCE_TIMEOUT_S = 70.0
# A connection that lasted at least this long was a working one: when it
# drops, reconnection starts again from the initial delay. One that dropped
# sooner (LFS answering IS_ISI and hanging up at once, over and over) keeps
# the delay growing, so that it cannot turn into a storm of connections.
_STABLE_CONNECTION_S = 30.0
# Put in the event queue to tell events() that no more events will come.
_EVENTS_END = object()


class InSimError(Exception):
    """Base class of the errors the InSim client raises by itself."""


class InSimConnectError(InSimError, ConnectionError):
    """The TCP connection to LFS could not be opened.

    ``retryable`` is false when trying again cannot help (the host name does
    not resolve), true when LFS may simply not be listening yet.
    """

    def __init__(self, message: str, *, retryable: bool = True) -> None:
        super().__init__(message)
        self.retryable = retryable


class InSimHandshakeError(InSimError):
    """LFS did not complete the IS_ISI / IS_VER exchange."""

    # A transport close before the first byte is different from a refusal
    # or a bad reply. A local LFS can do this while loading the main menu.
    closed_before_reply = False


class InSimVersionError(InSimHandshakeError):
    """LFS speaks an InSim version other than the one this client implements."""


class InSimProtocolError(InSimError):
    """The byte stream is not a sequence of InSim packets."""


# Why a connection ended, when LFS ended it (see InSimClient._serve).
_LFS_CLOSED = "LFS closed the connection"


@dataclass(slots=True)
class PitStopRecord:
    """A fused pit-stop record combining IS_PIT (start) and IS_PSF (end).

    LFS sends one IS_PIT when the driver enters the pit box (with the work
    request, fuel addition and post-stop tyre compounds) and one IS_PSF when
    the stop completes (with the wall-clock duration). Keeping them in a
    single dataclass per PLID makes endurance/strategy code trivial.
    """

    player_id: int
    laps_done: int
    fuel_add: int | None  # percent added; None when unknown (host hides fuel)
    penalty: int  # PENALTY_* served by the stop
    num_stops: int  # cumulative stops so far
    tyres: tuple[int, int, int, int]  # compounds after the stop
    work: int  # PSE_* bitfield
    work_labels: tuple[str, ...]  # decode_pit_work(work)
    flags: int  # PIF_* snapshot at IS_PIT
    stop_time_ms: int | None = None  # filled when IS_PSF arrives

    @property
    def completed(self) -> bool:
        return self.stop_time_ms is not None


def _event_log() -> deque:
    return deque(maxlen=_EVENT_LOG_MAX)


def _drop_player(log: deque, plid: int) -> None:
    """Remove the entries of one PLID from an event log, in place."""
    if any(entry.player_id == plid for entry in log):
        kept = [entry for entry in log if entry.player_id != plid]
        log.clear()
        log.extend(kept)


@dataclass(slots=True)
class _LapPace:
    """Official times between consecutive crossings by the same driver."""

    previous: InSimLap | None = None
    times: deque[int] = field(default_factory=lambda: deque(maxlen=3))
    mean_ms: int | None = None
    # With their number, and across the stops: a lap in the pits is missing.
    laps: deque[tuple[int, int]] = field(default_factory=lambda: deque(maxlen=PACE_LAPS))

    def break_off(self) -> None:
        """The laps from here on belong to another stint."""
        self.previous = None
        self.times.clear()
        self.mean_ms = None

    def cross(self, packet: InSimLap) -> None:
        before = self.previous
        if packet == before:
            return
        self.previous = packet
        # The first crossing after joining or an interruption starts a
        # known lap. Its incoming lap may include an unseen pit visit.
        if (
            before is None
            or packet.laps_done != before.laps_done + 1
            or packet.num_stops != before.num_stops
            or timed_ms(packet.lap_time_ms) is None
        ):
            self.times.clear()
        else:
            self.times.append(packet.lap_time_ms)
            # Out of the garage, LFS counts from one again.
            if self.laps and packet.laps_done <= self.laps[-1][0]:
                self.laps.clear()
            self.laps.append((packet.laps_done, packet.lap_time_ms))
        self.mean_ms = round(sum(self.times) / 3) if len(self.times) == 3 else None


@dataclass(slots=True)
class _Checkpoints:
    """Race clock at the start and up to three splits of one lap."""

    lap: int
    stops: int
    elapsed_ms: dict[int, int] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class _Incident:
    kind: str
    closing_kmh: float | None
    until: float

    @property
    def priority(self) -> float:
        # A wall report has no measured closing speed. Even zero is known.
        return self.closing_kmh if self.closing_kmh is not None else -1.0


@dataclass(slots=True)
class _DriverEvents:
    """Transient reports independent of the historical event logs."""

    incidents: deque[_Incident] = field(default_factory=deque)
    zones: tuple[str, ...] = ()
    repaired_until: float | None = None

    def current_incident(self, now: float) -> _Incident | None:
        while self.incidents and self.incidents[0].until <= now:
            self.incidents.popleft()
        return self.incidents[0] if self.incidents else None

    def note_incident(self, report: _Incident, now: float) -> None:
        # Keep the fastest unexpired contact first. A newer report of equal
        # or higher speed outlasts and supersedes the ones behind it. Slower
        # contacts can still be shown later, each with its own deadline.
        self.current_incident(now)
        while self.incidents and self.incidents[-1].priority <= report.priority:
            self.incidents.pop()
        self.incidents.append(report)

    def start_stop(self, work: int) -> None:
        self.zones = pit_repair_zones(work)
        self.repaired_until = None


@dataclass(slots=True)
class _RaceEntry:
    """One car across driver changes, until its slot is freed or the race ends."""

    entry_id: int = field(default_factory=lambda: next(_ENTRY_IDS))
    handovers: int = 0
    previous: str | None = None
    previous_runs: tuple[tuple[int, str], ...] = ()
    lap: int | None = None
    # IS_TOC names a new owner but does not confirm the incoming PType.
    waiting_for: int | None = None


@dataclass(slots=True)
class RaceContext:
    """Race-level state derived from InSim packets.

    One instance lives as long as the client that feeds it; consumers keep a
    reference and read it whenever they need the current state. It is not
    thread-safe (see the module docstring).

    Per-player tables are keyed by PLID. LFS reuses a PLID once its player
    has left the race, so everything recorded under a PLID is dropped when a
    new player takes it (see ``_on_new_player``).

    Two fields tell a consumer how far to trust the rest. ``connected`` is
    false while the client has no connection to LFS: nothing is being
    refreshed then, and what is left is the last state seen. Whenever
    ``session_generation`` differs from the value a consumer saw last, the
    laps and timing it knew are gone (a race start, or a new connection) and
    anything it derived from them must start again.
    """

    # True while the client that feeds this context holds a connection to LFS
    # on which the handshake completed. False before the first connection,
    # after it drops and after stop().
    connected: bool = False
    # Incremented each time the laps and timing history is thrown away: a race
    # (re)start (spontaneous IS_RST) and a reconnection.
    session_generation: int = 0
    lfs_version: str | None = None  # IS_VER Version, e.g. "0.8B"
    lfs_product: str | None = None  # IS_VER Product: DEMO / S1 / S2 / S3
    insim_version: int | None = None  # the InSim version LFS agreed to speak
    track: str | None = None
    weather: int | None = None
    wind: int | None = None
    race_laps: int | None = None
    qual_minutes: int | None = None
    race_in_progress: int | None = None
    view_player_id: int | None = None
    # The overlay may infer a viewed car. Observer needs both the actual
    # camera target (IS_STA) and a local human driver (IS_NPL).
    _reported_view_id: int | None = field(default=None, init=False)
    _local_driver_id: int | None = field(default=None, init=False)
    _reported_players: int = field(default=0, init=False)
    _state_at: float | None = field(default=None, init=False)
    _roster_revision: int = field(default=0, init=False)
    _unconfirmed_owners: set[int] = field(default_factory=set, init=False)
    _entries: dict[int, _RaceEntry] = field(
        default_factory=lambda: defaultdict(_RaceEntry), init=False
    )
    _vacated_slots: set[int] = field(default_factory=set, init=False)
    # From IS_STA: the ISS_* state flags (in game, replay, paused, free view
    # ...) and the camera selected in game (VIEW_*).
    state_flags: int | None = None
    in_game_cam: int | None = None
    replay_speed: float = 1.0  # also from IS_STA; 1.0 outside a replay
    # Session facts from IS_RST. The client asks for one at connect (TINY_RST),
    # so they are known without waiting for the next race start.
    host_flags: int | None = None  # HOSTF_* race rules
    timing: int | None = None  # raw Timing byte (see ``num_splits``)
    num_nodes: int | None = None  # nodes in the path
    finish_node: int | None = None  # node index of the finish line
    split_nodes: tuple[int, int, int] | None = None  # node index of each split
    # A requested IS_RST may arrive before IS_STA identifies the current track.
    _split_track: str | None = field(default=None, init=False)
    # Per-PLID player info, populated from IS_NPL and pruned by IS_PLL.
    players: dict[int, InSimNewPlayer] = field(default_factory=dict)
    # Last lap / split for each PLID.
    last_lap_ms: dict[int, int] = field(default_factory=dict)
    last_split_ms: dict[int, dict[int, int]] = field(default_factory=dict)
    # Latest hot-lap-valid violation per PLID.
    last_hlv: dict[int, InSimHotLapValid] = field(default_factory=dict)
    # Number of completed laps per PLID (incremented on every IS_LAP).
    lap_count: dict[int, int] = field(default_factory=dict)
    # IS_LAP.LapsDone includes the laps driven before we connected. Keep
    # the packet count above unchanged for capture boundaries and CSVs.
    race_laps_done: dict[int, int] = field(default_factory=dict, init=False)
    # Per-PLID list of completed lap times (ms).
    lap_times_ms: dict[int, list[int]] = field(default_factory=dict)
    # The laps of each car, by their place in the list above (from 1), that
    # are not laps of a stint: the car was in the pit lane, at its box, in
    # the garage or changing driver during them (see ``lap_averages``).
    pit_laps: dict[int, set[int]] = field(default_factory=dict)
    # Stint pace is reset independently of session bests and recorded laps.
    _pace: dict[int, _LapPace] = field(default_factory=lambda: defaultdict(_LapPace), init=False)
    _checkpoints: dict[int, _Checkpoints] = field(default_factory=dict, init=False)
    # A spontaneous race start arms one reading of the grid, before it moves.
    # An answer to TINY_RST halfway through a race can never provide a grid.
    _pending_grid_size: int = field(default=0, init=False)
    grid_positions: dict[int, int] = field(default_factory=dict, init=False)
    # Per-PLID list of {split: split_time_ms} dicts, in order of completion.
    split_times_ms: dict[int, list[dict[int, int]]] = field(default_factory=dict)
    # Per-PLID splits of the lap in progress (see ``current_lap_splits``).
    _pending_splits: dict[int, dict[int, int]] = field(default_factory=dict)
    # Per-PLID fuel % at the end of each lap (IS_LAP Fuel200 / 2); an entry is
    # None when the host hides fuel ("/showfuel no").
    lap_fuel_pct: dict[int, list[float | None]] = field(default_factory=dict)
    # Last MCI snapshot (multi-car traffic).
    last_mci: InSimMCI | None = None
    # How often LFS gives the places of the cars, in seconds; 0: not known.
    cars_every_s: float = 0.0
    _car_times: EvenTimes = field(default_factory=EvenTimes, init=False, repr=False, compare=False)
    # Per-PLID merged cache of the latest CompCar seen across IS_MCI
    # packets, with the monotonic time at which the car was there. LFS
    # caps IS_MCI at 16 cars per packet, so with >16 cars on track the
    # server splits one update across multiple back-to-back packets;
    # we merge by PLID so ``last_mci.cars`` reflects the FULL grid
    # instead of just the last batch (a missing view car in the
    # surviving batch silently froze the radar / gap modules).
    _mci_cars_by_plid: dict[int, tuple[CompCar, float]] = field(default_factory=dict)
    # Rolling event logs, all players together, newest last. Each keeps its
    # last ``_EVENT_LOG_MAX`` entries and is emptied by a race start.
    hlv_events: deque[InSimHotLapValid] = field(default_factory=_event_log)
    obh_events: deque[InSimObjectHit] = field(default_factory=_event_log)
    pit_stops: deque[PitStopRecord] = field(default_factory=_event_log)
    car_contacts: deque[InSimCarContact] = field(default_factory=_event_log)
    driver_swaps: deque[InSimTakeOverCar] = field(default_factory=_event_log)
    penalty_events: deque[InSimPenalty] = field(default_factory=_event_log)
    flag_events: deque[InSimFlag] = field(default_factory=_event_log)
    car_state_events: deque[InSimCarStateChanged] = field(default_factory=_event_log)
    # Per-PLID pending IS_PIT awaiting its matching IS_PSF.
    _pending_pits: dict[int, PitStopRecord] = field(default_factory=dict)
    # A finish after an interrupted visit must not create another stop.
    _interrupted_pits: set[int] = field(default_factory=set, init=False)
    # IS_PSF has no work or lap fields. Keep its actual matching IS_PIT
    # separately from the historical log, which may contain older drivers.
    _pending_local_stop: PitStopRecord | None = field(default=None, init=False)
    _last_local_stop: tuple[InSimPitStopFinish, PitStopRecord | None] | None = field(
        default=None, init=False
    )
    _driver_events: dict[int, _DriverEvents] = field(
        default_factory=lambda: defaultdict(_DriverEvents), init=False
    )
    # Connections on the host keyed by UCID (populated from IS_NCN/IS_CNL).
    connections: dict[int, InSimNewConnection] = field(default_factory=dict)
    # Car currently selected by each connection (UCID -> car id), from IS_SLC.
    # ``""`` means the connection has no car selected.
    selected_cars: dict[int, str] = field(default_factory=dict)
    # Latest mods-allowed list from the host (None = unknown / unrestricted).
    allowed_mods: tuple[str, ...] | None = None
    # Latest pit-lane fact per PLID (PITLANE_EXIT / ENTER / DT / SG / ...).
    pit_lane: dict[int, int] = field(default_factory=dict)
    # Last vote action seen on the host (None = no vote pending / cancelled).
    last_vote_action: int | None = None
    # Per-PLID provisional finish (IS_FIN, before result is confirmed).
    finishes: dict[int, InSimFinish] = field(default_factory=dict)
    # IS_FIN carries no driver identity. A freed slot keeps its historical
    # result, but its next owner has to cross the line in their own right.
    _retired_finishes: set[int] = field(default_factory=set, init=False)
    # Per-PLID confirmed race result (IS_RES).
    results: dict[int, InSimResult] = field(default_factory=dict)
    # IS_LAP, IS_SPX and IS_PIT also report the current penalty, even
    # when we joined after it was given. Only IS_PEN describes a change.
    penalties: dict[int, int] = field(default_factory=dict)
    # Per-PLID active flags: {FLG_BLUE / FLG_YELLOW: PLID of the obstructed car}.
    flag_state: dict[int, dict[int, int]] = field(default_factory=dict)
    # The capture loop sleeps between snapshots. A change to a driver
    # warning wakes it without increasing the regular publication rate.
    _alert_changed: asyncio.Event | None = field(
        default=None, init=False, repr=False, compare=False
    )
    # Latest PIF_* flags per PLID, updated by IS_NPL and IS_PFL.
    player_flags: dict[int, int] = field(default_factory=dict)
    # Players sitting in the garage after a telepit (IS_PLP): they keep their
    # slot and come back with an IS_NPL of the same PLID.
    tele_pits: set[int] = field(default_factory=set)
    # Latest in-game camera per PLID (IS_CCH); useful to suspend telemetry
    # when the driver leaves cockpit view.
    camera: dict[int, int] = field(default_factory=dict)
    # Latest interface mode per UCID (IS_CIM) — (mode, sub_mode, sel_type).
    interface_mode: dict[int, tuple[int, int, int]] = field(default_factory=dict)

    # -- derived values -------------------------------------------------------

    @property
    def game_pace(self) -> float:
        """Seconds of the race in one of the clock: 0 in a pause, 0.5 in a slow replay."""
        return 0.0 if (self.state_flags or 0) & ISS_PAUSED else self.replay_speed

    def race_entry(self, plid: int) -> _RaceEntry:
        """A position may arrive before the first player-list response."""
        return self._entries[plid]

    @property
    def local_spectator(self) -> bool:
        """Only a complete roster without a local human proves spectator status."""
        if (
            not self.connected
            or not self.players
            or self._reported_players != len(self.players)
            or not self._mci_cars_by_plid.keys() <= self.players.keys()
            or self._unconfirmed_owners
            or self._local_driver_id is not None
        ):
            return False
        for player in self.players.values():
            if player.player_type & PTYPE_AI:
                continue
            if not player.player_type & PTYPE_REMOTE:
                return False
            connection = self.connections.get(player.connection_id)
            if connection and not connection.flags & _NCN_REMOTE:
                return False
        return True

    @property
    def viewing_local_driver(self) -> bool:
        """InSim confirms the camera is on the human driving on this client."""
        plid = self.view_player_id
        return bool(
            plid
            and plid == self._reported_view_id
            and self.in_game_cam != VIEW_ANOTHER
            and self._is_local_driver(plid)
        )

    def _is_local_driver(self, plid: int) -> bool:
        if plid != self._local_driver_id or plid in self._unconfirmed_owners:
            return False
        player = self.players.get(plid)
        if player is None or player.player_type & (PTYPE_REMOTE | PTYPE_AI):
            return False
        connection = self.connections.get(player.connection_id)
        flags = self.state_flags or 0
        return bool(
            self.connected
            and flags & ISS_GAME
            and not flags & (ISS_REPLAY | ISS_FRONT_END)
            and not (connection and connection.flags & _NCN_REMOTE)
            and plid not in self.tele_pits
        )

    @property
    def view_last_stop(self) -> tuple[InSimPitStopFinish, PitStopRecord | None] | None:
        """Only the current local driver's completed stop and known work."""
        last = self._last_local_stop
        if last and last[0].player_id == self.view_player_id and self.viewing_local_driver:
            return last
        return None

    @property
    def num_splits(self) -> int | None:
        """Split lines per lap, or ``None`` when unknown or not timed.

        InSim.txt, IS_RST ``Timing`` byte: "bits 6 and 7 (Timing & 0xc0):
        0x40: standard lap timing is being used / 0x80: custom timing - user
        checkpoints have been placed / 0xc0: no lap timing"; "bits 0 and 1
        (Timing & 0x03): number of checkpoints if lap timing is enabled".
        """
        if self.timing is None or self.timing & 0xC0 not in (0x40, 0x80):
            return None
        return self.timing & 0x03

    def current_lap_splits(self, player_id: int) -> dict[int, int]:
        """Split times (ms) of the lap ``player_id`` is driving now.

        Unlike ``last_split_ms``, which keeps the last time seen at each
        split, this is emptied when the lap completes (IS_LAP), so it never
        shows a split of the previous lap.
        """
        return dict(self._pending_splits.get(player_id, ()))

    def three_lap_pace_ms(self, player_id: int) -> int | None:
        """Mean of the last three fully timed laps without a pit visit."""
        pace = self._pace.get(player_id)
        return pace.mean_ms if pace is not None else None

    def recent_laps(self, player_id: int) -> list[tuple[int, int]]:
        """The last whole laps, as (number, ms), without those that went through the pits."""
        pace = self._pace.get(player_id)
        return list(pace.laps) if pace is not None else []

    def driver_events(self, plid: int) -> dict[str, Any]:
        """Current incident and reported pit work for this car, in any session."""
        events = self._driver_events.get(plid)
        if events is None:
            return {}
        now = time.monotonic()
        active: dict[str, Any] = {}
        incident = events.current_incident(now)
        if incident is not None:
            active["incident"] = incident.kind
            if incident.closing_kmh is not None:
                active["closing_kmh"] = incident.closing_kmh
        if events.zones and (events.repaired_until is None or now < events.repaired_until):
            active["repair"] = "repairing" if events.repaired_until is None else "repaired"
            active["zones"] = list(events.zones)
        if not active:
            self._driver_events.pop(plid, None)
        return active

    def last_checkpoint(self, plid: int) -> list[int] | None:
        """Return [lap, split, race clock in ms], with split zero for a finish."""
        points = self._checkpoints.get(plid)
        if self.race_in_progress != 1 or points is None or not points.elapsed_ms:
            return None
        point = max(points.elapsed_ms)
        # Internally a finish anchors the following lap. For display it
        # belongs to the lap completed, even when IS_MCI arrives first.
        lap = points.lap if point else points.lap - 1
        return [lap, point, points.elapsed_ms[point]]

    def checkpoint_gap_ms(self, leader_id: int, trailing_id: int, lap: int) -> int | None:
        """Race gap at the last point both cars passed on the given lap."""
        if self.race_in_progress != 1 or lap <= 0 or leader_id == trailing_id:
            return None
        front = self._checkpoints.get(leader_id)
        rear = self._checkpoints.get(trailing_id)
        if front is None or rear is None or front.lap != lap or rear.lap != lap:
            return None
        point = max(front.elapsed_ms.keys() & rear.elapsed_ms.keys(), default=None)
        if point is None:
            return None
        gap = rear.elapsed_ms[point] - front.elapsed_ms[point]
        # An overtake since that crossing has reversed the order.
        return gap if gap >= 0 else None

    def delayed_car_ids(self, now: float) -> set[int]:
        """Positions marked as lagging or expired since the last MCI packet."""
        if self.last_mci is None:
            return set()
        delayed = set()
        for car in self.last_mci.cars:
            cached = self._mci_cars_by_plid.get(car.player_id)
            if car.info & CCI_LAG or (cached is not None and now - cached[1] > _MCI_STALE_S):
                delayed.add(car.player_id)
        return delayed

    @property
    def cars_seen_at(self) -> float | None:
        """Monotonic time at which the cars were at their newest positions."""
        return max((at for _car, at in self._mci_cars_by_plid.values()), default=None)

    def car_seen_at(self, player_id: int) -> float | None:
        """Monotonic time at which this car was at its latest position."""
        cached = self._mci_cars_by_plid.get(player_id)
        return cached[1] if cached is not None else None

    def has_finished(self, player_id: int) -> bool:
        """Has the current occupant of this slot received IS_FIN?"""
        return player_id in self.finishes and player_id not in self._retired_finishes

    # -- connection state -----------------------------------------------------

    def mark_disconnected(self) -> None:
        """The connection to LFS is gone: nothing here is refreshed any more.

        The cars last reported by IS_MCI are dropped at once, because a
        frozen traffic snapshot shows as ghost cars on the radar. The rest
        (laps, players, track) stays readable as the last known state until
        a new connection replaces it.
        """
        self.connected = False
        self._entries.clear()
        self._vacated_slots.clear()
        self._reset_live_stops()
        self._clear_grid()
        self._checkpoints.clear()
        self._driver_events.clear()
        self._mci_cars_by_plid.clear()
        self.last_mci = None

    @property
    def alert_changed(self) -> asyncio.Event:
        """Coalesce alert transitions until the capture publishes them."""
        if self._alert_changed is None:
            self._alert_changed = asyncio.Event()
        return self._alert_changed

    def reset_session(self) -> None:
        """Start again from nothing, as the same object.

        Called when a new connection replaces a lost one: LFS may have been
        restarted, be on another track or in another session, so nothing of
        the old state can be assumed. Consumers keep their reference to the
        context and see ``session_generation`` change.
        """
        generation, every_s = self.session_generation, self.cars_every_s
        if self._alert_changed is not None:
            self._alert_changed.set()  # Wake any reader still waiting on the old connection.
        fresh = RaceContext()
        for spec in dataclasses.fields(self):
            setattr(self, spec.name, getattr(fresh, spec.name))
        self.session_generation = generation + 1
        self.cars_every_s = every_s  # every connection asks for the same

    # -- packet handlers ------------------------------------------------------

    def update(self, packet: object) -> None:
        """Fold one parsed InSim packet into the context.

        Packet types the context has no use for are ignored.
        """
        handler = _CONTEXT_HANDLERS.get(type(packet))
        if handler is not None:
            handler(self, packet)

    def _on_version(self, packet: InSimVersion) -> None:
        self.lfs_version = packet.version
        self.lfs_product = packet.product
        self.insim_version = packet.insim_ver

    def _on_state(self, packet: InSimState) -> None:
        session_changed = (
            self.track != packet.track or self.race_in_progress != packet.race_in_progress
        )
        changed_flags = (self.state_flags or 0) ^ packet.flags
        if session_changed or changed_flags & (ISS_GAME | ISS_REPLAY | ISS_FRONT_END):
            self._reset_live_stops()
            if self.state_flags is not None:
                self._entries.clear()
                self._vacated_slots.clear()
        if self.track and self.track != packet.track:
            self._local_driver_id = None
        if self.track != packet.track or packet.race_in_progress != 1:
            self._clear_grid()
        if session_changed:
            self._checkpoints.clear()
            self._driver_events.clear()
        if self._split_track is not None and packet.track != self._split_track:
            # A node number has no meaning on another circuit. Wait for
            # its IS_RST even if we later return to the original circuit.
            self.split_nodes = None
            self._split_track = None
        self.race_in_progress = packet.race_in_progress
        self.qual_minutes = packet.qual_minutes
        self.race_laps = packet.race_laps
        self.track = packet.track
        self.weather = packet.weather
        self.wind = packet.wind
        self.state_flags = packet.flags
        self.in_game_cam = packet.in_game_cam
        self.replay_speed = packet.replay_speed
        self._reported_view_id = packet.view_plid if packet.num_players else None
        self._reported_players = packet.num_players
        self._state_at = time.monotonic()
        # IS_STA arrives before the car is on track during the
        # initial InSim handshake — ViewPLID is 0 then. Don't let
        # that zero clobber a real PLID we may already have
        # inferred from IS_NPL. Only adopt non-zero values
        # or clear when we genuinely have no candidate.
        if packet.view_plid:
            self.view_player_id = packet.view_plid
        elif not self.players:
            self.view_player_id = None

    def _on_race_start(self, packet: InSimRaceStart) -> None:
        # "ReqI: 0 unless this is a reply to an TINY_RST request".
        requested = packet.req_i != 0
        if requested and not packet.track:
            return  # asked while no session is loaded: nothing to learn
        if requested and self.track and self.track != packet.track:
            return  # a late answer from the previous circuit
        self.host_flags = packet.flags
        self.timing = packet.timing
        self.num_nodes = packet.num_nodes
        self.finish_node = packet.finish_node
        self.split_nodes = (packet.split1_node, packet.split2_node, packet.split3_node)
        self._split_track = packet.track
        if requested:
            # The answer to our TINY_RST describes the session that is
            # running; it does not start one, so the laps stay. IS_STA, asked
            # for at the same time, is the authority on track and weather.
            return
        self.race_laps = packet.race_laps
        self.qual_minutes = packet.qual_minutes
        self.track = packet.track
        self.weather = packet.weather
        self.wind = packet.wind
        self._reset_race_state()
        if packet.race_laps and not packet.qual_minutes:
            self._pending_grid_size = packet.num_players

    def _reset_race_state(self) -> None:
        """Forget what belongs to the race that just ended.

        A spontaneous IS_RST means the race was (re)started — typically via
        /restart, /track, exit-to-pits-and-rejoin, or moving to a different
        host. Per-driver lap counters and timing state from the previous
        run are no longer valid; if we keep them around the capture loop's
        ``cur_lap > last_lap_count`` check stops firing (because the new
        lap 1 is < the old last lap count) and laps stop being recorded.
        Clearing everything here is the same approach used by
        Detect&Monitor and matches LFS' own behaviour.
        """
        self._local_driver_id = None
        self._state_at = None
        self._entries.clear()
        self._vacated_slots.clear()
        self.last_lap_ms.clear()
        self.last_split_ms.clear()
        self.lap_count.clear()
        self.race_laps_done.clear()
        self.lap_times_ms.clear()
        self.pit_laps.clear()
        self._pace.clear()
        self._clear_grid()
        self._checkpoints.clear()
        self.split_times_ms.clear()
        self._pending_splits.clear()
        self.lap_fuel_pct.clear()
        self.last_hlv.clear()
        self.hlv_events.clear()
        self.obh_events.clear()
        self.pit_stops.clear()
        self._reset_live_stops()
        self._driver_events.clear()
        self.car_contacts.clear()
        self.finishes.clear()
        self._retired_finishes.clear()
        self.results.clear()
        self.driver_swaps.clear()
        self.penalties.clear()
        self.penalty_events.clear()
        self.flag_state.clear()
        self.flag_events.clear()
        self.car_state_events.clear()
        self.tele_pits.clear()
        # Everybody starts on the grid: a pit-lane fact from the previous
        # race would show cars "in the pits" until they next drove through.
        self.pit_lane.clear()
        # Drop the merged IS_MCI cache too so a restart on a
        # smaller grid doesn't keep ghost cars from the previous
        # session.
        self._mci_cars_by_plid.clear()
        self.last_mci = None
        self.session_generation += 1

    def _break_stint(self, plid: int) -> None:
        if (pace := self._pace.get(plid)) is not None:
            pace.break_off()
        self._checkpoints.pop(plid, None)
        # What breaks the stint is in the lap under way.
        self._mark_pit_lap(plid)

    def _mark_pit_lap(self, plid: int) -> None:
        """The lap ``plid`` is on is not a lap of its stint."""
        on = len(self.lap_times_ms.get(plid, ())) + 1
        self.pit_laps.setdefault(plid, set()).add(on)

    def _on_new_player(self, packet: InSimNewPlayer) -> None:
        if packet.num_in_race == 0:
            # "NumP: number in race - ZERO if this is a join request": a guest
            # asking to join (sent only with ISF_REQ_JOIN), not a player.
            return
        plid = packet.player_id
        previous = self.players.get(plid)
        entry = self._entries.get(plid)
        confirming = False
        if entry and entry.waiting_for is not None:
            if entry.waiting_for != packet.connection_id:
                return  # A roster reply from before IS_TOC cannot reauthorize the old driver.
            entry.waiting_for = None
            confirming = True
        if (
            entry
            and entry.handovers
            and not packet.player_name.strip()
            and not packet.player_type & PTYPE_AI
        ):
            connection = self.connections.get(packet.connection_id)
            if connection is not None:
                packet.player_name = connection.player_name
                packet.name_runs = connection.name_runs
        self._vacated_slots.discard(plid)
        replaced = previous is not None and (
            previous.connection_id != packet.connection_id or previous.car_name != packet.car_name
        )
        if replaced:
            confirming = False
            self._entries.pop(plid, None)
            self.grid_positions.pop(plid, None)
            if plid in self.finishes:
                self._retired_finishes.add(plid)
        if replaced or (previous is None and not confirming):
            # A PLID we do not hold is a driver new to the race, and LFS hands
            # a freed PLID to the next one who joins: whatever is still filed
            # under this number belongs to somebody who left.
            self._forget_player_history(plid)
        if packet.req_i == 0:
            # A spontaneous IS_NPL for a known player: "if PLID already
            # exists, then leaving pits". An answer to our TINY_NPL (ReqI set)
            # only lists the player and says nothing about the garage.
            self.tele_pits.discard(plid)
            self._break_stint(plid)
        if not confirming and (
            not packet.req_i
            or previous is None
            or replaced
            or (previous.player_type ^ packet.player_type) & (PTYPE_REMOTE | PTYPE_AI)
        ):
            self._forget_driver_stop(plid)
        # A refresh of the same roster leaves open camera controls valid.
        if not packet.req_i or not previous or replaced:
            self._roster_revision += 1
        self._unconfirmed_owners.discard(plid)
        if not confirming and (not packet.req_i or replaced):
            self._driver_events.pop(plid, None)
        self.players[plid] = packet
        self.player_flags[plid] = packet.flags
        # In single-player LFS doesn't always send a fresh IS_STA
        # when the user spawns into the car: the InSim handshake's
        # initial IS_STA arrives before the car is on track, so
        # ``view_player_id`` stays 0 and every MCI-driven overlay
        # (radar, gap-ahead/behind, speed-delta-vs-PB) silently
        # disables. Fall back to the local driver here so those overlays
        # light up as soon as the car appears. "PType: bit 1: AI / bit 2:
        # remote": an AI or somebody else's car is never that driver.
        if not packet.player_type & (PTYPE_AI | PTYPE_REMOTE):
            if self._local_driver_id is not None and self._local_driver_id != plid:
                self._forget_driver_stop(self._local_driver_id)
            self._local_driver_id = plid
            if not self.view_player_id:
                self.view_player_id = plid
        elif self._local_driver_id == plid:
            self._local_driver_id = None

    def _forget_player_history(self, plid: int) -> None:
        """Drop everything recorded under ``plid`` for a previous owner.

        ``finishes`` and ``results`` keep the race outcome until the next
        race starts. Use ``has_finished`` for the live grid.
        """
        for table in (
            self.last_lap_ms,
            self.last_split_ms,
            self.last_hlv,
            self.lap_count,
            self.race_laps_done,
            self.lap_times_ms,
            self.pit_laps,
            self._pace,
            self._checkpoints,
            self.split_times_ms,
            self._pending_splits,
            self.lap_fuel_pct,
            self._driver_events,
            self.penalties,
            self.flag_state,
            self.pit_lane,
            self.camera,
        ):
            table.pop(plid, None)
        for log in (
            self.hlv_events,
            self.obh_events,
            self.pit_stops,
            self.driver_swaps,
            self.penalty_events,
            self.flag_events,
            self.car_state_events,
        ):
            _drop_player(log, plid)

    def _on_player_telepit(self, packet: InSimPlayerTelepit) -> None:
        plid = packet.player_id
        self._pending_grid_size = 0
        self._break_stint(plid)
        self.tele_pits.add(plid)
        self._driver_events.pop(plid, None)
        # A garage jump can bypass the flag-off packet as well as the pit exit.
        self.flag_state.pop(plid, None)
        self.pit_lane.pop(plid, None)
        self._forget_driver_stop(plid)
        self._pending_splits.pop(plid, None)
        self._drop_from_traffic(plid)

    def _on_player_leaves(self, packet: InSimPlayerLeaves) -> None:
        # IS_PLL frees the slot: the player is gone, and so is every piece of
        # live state. The laps and events stay until the PLID is given to
        # somebody else, so they can still be read after the driver has left.
        plid = packet.player_id
        self.players.pop(plid, None)
        self._entries.pop(plid, None)
        self._vacated_slots.add(plid)
        self._roster_revision += 1
        self._unconfirmed_owners.discard(plid)
        if self._local_driver_id == plid:
            self._local_driver_id = None
        if self._reported_view_id == plid:
            self._reported_view_id = None
        self._pending_grid_size = 0
        self.grid_positions.pop(plid, None)
        self._break_stint(plid)
        self._driver_events.pop(plid, None)
        if plid in self.finishes:
            self._retired_finishes.add(plid)
        self.player_flags.pop(plid, None)
        self.tele_pits.discard(plid)
        self.camera.pop(plid, None)
        self.pit_lane.pop(plid, None)
        self.penalties.pop(plid, None)
        self.flag_state.pop(plid, None)
        self._forget_driver_stop(plid)
        self._pending_splits.pop(plid, None)
        # Evict from the merged IS_MCI cache too so the next
        # snapshot rebuild doesn't keep showing a ghost car.
        self._drop_from_traffic(plid)
        if self.view_player_id == plid:
            self.view_player_id = None  # the next IS_STA names the car viewed now

    def _drop_from_traffic(self, plid: int) -> None:
        if self._mci_cars_by_plid.pop(plid, None) is not None and self.last_mci is not None:
            self.last_mci = InSimMCI(cars=[car for car, _ in self._mci_cars_by_plid.values()])

    def _clear_track(self) -> None:
        """No car is on the track any more: drop what only a car on track has."""
        self._reported_view_id = None
        self._entries.clear()
        self._vacated_slots.clear()
        self._state_at = None
        self._roster_revision += 1
        self._pace.clear()
        self._clear_grid()
        self._checkpoints.clear()
        self.tele_pits.clear()
        self.pit_lane.clear()
        self.penalties.clear()
        self.flag_state.clear()
        self._reset_live_stops()
        self._driver_events.clear()
        self._pending_splits.clear()
        self._mci_cars_by_plid.clear()
        self.last_mci = None

    def _clear_players(self) -> None:
        """Nobody is in the race any more (TINY_CLR, TINY_MPE)."""
        self._unconfirmed_owners.clear()
        self._clear_track()
        self._retired_finishes.update(self.finishes)
        self.players.clear()
        self._local_driver_id = None
        self.player_flags.clear()
        self.camera.clear()
        self.view_player_id = None

    def _on_tiny(self, packet: InSimTiny) -> None:
        sub_t = packet.sub_t
        if sub_t == TINY_REN:
            # "race end (return to pre-race screen)". The cars are gone
            # from the track, but the players stay on the grid with their
            # PLIDs (only IS_PLL and TINY_CLR take a slot away), and so do
            # their laps until the next race starts.
            self._clear_track()
            self.split_nodes = None
            self._split_track = None
        elif sub_t == TINY_CLR:
            # "all players cleared from race (e.g. /clear)".
            self._clear_players()
        elif sub_t == TINY_MPE:
            # "On ending or leaving a host": the connection list and the rules
            # of that host no longer apply.
            self._clear_players()
            self.connections.clear()
            self.selected_cars.clear()
            self.interface_mode.clear()
            self.allowed_mods = None
            self.last_vote_action = None
            self.host_flags = None
            self.timing = None
            self.num_nodes = None
            self.finish_node = None
            self.split_nodes = None
            self._split_track = None
        elif sub_t == TINY_VTC:
            # "When a vote is cancelled, LFS sends this IS_TINY".
            self.last_vote_action = None

    def _on_lap(self, packet: InSimLap) -> None:
        self._pending_grid_size = 0
        plid = packet.player_id
        self._end_unconfirmed_repair(plid)
        if plid not in self.tele_pits:
            self.penalties[plid] = packet.penalty
        if plid not in self.tele_pits and not self.pit_lane.get(plid):
            self._pace[plid].cross(packet)
            if self.race_in_progress == 1 and packet.laps_done > 0:
                # The finish of lap N is point zero of lap N + 1.
                points = _Checkpoints(packet.laps_done + 1, packet.num_stops)
                if packet.elapsed_time_ms > 0:
                    points.elapsed_ms[0] = packet.elapsed_time_ms
                self._checkpoints[plid] = points
            else:
                self._checkpoints.pop(plid, None)
        self.last_lap_ms[plid] = packet.lap_time_ms
        self.lap_count[plid] = self.lap_count.get(plid, 0) + 1
        self.race_laps_done[plid] = packet.laps_done
        self.lap_times_ms.setdefault(plid, []).append(packet.lap_time_ms)
        if plid in self.tele_pits or self.pit_lane.get(plid):
            # The line was crossed inside the pit lane: the lap that begins
            # here starts in it, whichever side of the line the box is on.
            self._mark_pit_lap(plid)
        self.lap_fuel_pct.setdefault(plid, []).append(packet.fuel_pct)
        pending = self._pending_splits.pop(plid, {})
        self.split_times_ms.setdefault(plid, []).append(pending)

    def _on_split(self, packet: InSimSplit) -> None:
        self._pending_grid_size = 0
        plid = packet.player_id
        if plid in self.tele_pits:
            return
        self._end_unconfirmed_repair(plid)
        self.penalties[plid] = packet.penalty
        self.last_split_ms.setdefault(plid, {})[packet.split] = packet.split_time_ms
        self._pending_splits.setdefault(plid, {})[packet.split] = packet.split_time_ms
        if self.race_in_progress == 1 and not self.pit_lane.get(plid):
            self._record_split_clock(packet)

    def _record_split_clock(self, packet: InSimSplit) -> None:
        # IS_SPX has no lap number. Use a fresh position when joining a
        # race in progress, or the lap started by an observed IS_LAP.
        plid = packet.player_id
        count = self.num_splits if self.timing is not None else 3
        if not count or not 1 <= packet.split <= count or packet.elapsed_time_ms <= 0:
            return
        points = self._checkpoints.get(plid)
        if points is not None and packet.elapsed_time_ms <= max(
            points.elapsed_ms.values(), default=0
        ):
            return  # A delayed split can arrive after the next crossing.
        cached = self._mci_cars_by_plid.get(plid)
        if cached is not None and time.monotonic() - cached[1] <= _MCI_STALE_S:
            car = cached[0]
            if car.info & CCI_LAG or car.lap <= 0:
                return
            lap = car.lap
        elif points is not None and 0 in points.elapsed_ms:
            lap = points.lap
        else:
            return
        if points is not None and lap < points.lap:
            return
        if points is None or points.lap != lap or points.stops != packet.num_stops:
            points = self._checkpoints[plid] = _Checkpoints(lap, packet.num_stops)
        points.elapsed_ms[packet.split] = packet.elapsed_time_ms

    def _note_incident(self, kind: str, speed_ms: float | None, *plids: int) -> None:
        # IS_CON and IS_OBH encode SpClose in 12 bits at 0.1 m/s per unit.
        closing_kmh = None
        if (
            isinstance(speed_ms, (int, float))
            and not isinstance(speed_ms, bool)
            and 0 <= speed_ms <= 0xFFF / 10
        ):
            closing_kmh = round(speed_ms * SPEED_MS_TO_KMH, 1)
        now = time.monotonic()
        report = _Incident(kind, closing_kmh, now + _INCIDENT_HOLD_S)
        for plid in plids:
            if plid and plid not in self.tele_pits:
                self._driver_events[plid].note_incident(report, now)

    def _on_hot_lap_valid(self, packet: InSimHotLapValid) -> None:
        self.last_hlv[packet.player_id] = packet
        self.hlv_events.append(packet)
        if packet.hlvc == HLVC_WALL:
            self._note_incident("wall", None, packet.player_id)

    def _on_object_hit(self, packet: InSimObjectHit) -> None:
        self.obh_events.append(packet)
        self._note_incident("object", packet.closing_speed_ms, packet.player_id)

    def _reset_live_stops(self) -> None:
        self._last_local_stop = None
        self._pending_local_stop = None
        self._interrupted_pits.update(self._pending_pits)
        self._pending_pits.clear()

    def _interrupt_stop(self, plid: int) -> None:
        pending = self._pending_pits.pop(plid, None)
        if pending is not None:
            self._interrupted_pits.add(plid)
            if self._pending_local_stop is pending:
                self._pending_local_stop = None

    def _forget_driver_stop(self, plid: int) -> None:
        self._interrupt_stop(plid)
        self._forget_private_stop(plid)

    def _forget_private_stop(self, plid: int) -> None:
        # A change of driver does not interrupt work on the car itself.
        if self._pending_local_stop and self._pending_local_stop.player_id == plid:
            self._pending_local_stop = None
        if self._last_local_stop and self._last_local_stop[0].player_id == plid:
            self._last_local_stop = None

    def _on_pit(self, packet: InSimPit) -> None:
        self._break_stint(packet.player_id)
        if packet.player_id not in self.tele_pits:
            self.penalties[packet.player_id] = packet.penalty
            self._driver_events[packet.player_id].start_stop(packet.work)
        rec = PitStopRecord(
            player_id=packet.player_id,
            laps_done=packet.laps_done,
            fuel_add=packet.fuel_add,
            penalty=packet.penalty,
            num_stops=packet.num_stops,
            tyres=packet.tyres,
            work=packet.work,
            work_labels=tuple(decode_pit_work(packet.work)),
            flags=packet.flags,
        )
        self._interrupted_pits.discard(packet.player_id)
        self._pending_pits[packet.player_id] = rec
        if self._is_local_driver(packet.player_id):
            self._pending_local_stop = rec
        self.pit_stops.append(rec)

    def _on_pit_stop_finish(self, packet: InSimPitStopFinish) -> None:
        if packet.player_id in self._interrupted_pits:
            self._interrupted_pits.remove(packet.player_id)
            return
        self._break_stint(packet.player_id)
        rec = self._pending_pits.pop(packet.player_id, None)
        # Require confirmed ownership at both ends of a matched stop.
        # When joining mid-stop both references are None: only time is known.
        if self._is_local_driver(packet.player_id) and rec is self._pending_local_stop:
            self._last_local_stop = (packet, rec)
            self._pending_local_stop = None
        if rec is not None:
            rec.stop_time_ms = packet.stop_time_ms
            events = self._driver_events.get(packet.player_id)
            if events is not None and events.zones:
                events.repaired_until = time.monotonic() + _REPAIRED_HOLD_S
            return
        # No matching IS_PIT seen (e.g. we joined mid-stop) — still
        # record the duration so callers can count stops correctly.
        self.pit_stops.append(
            PitStopRecord(
                player_id=packet.player_id,
                laps_done=0,
                fuel_add=None,
                penalty=0,
                num_stops=0,
                tyres=(0, 0, 0, 0),
                work=0,
                work_labels=(),
                flags=0,
                stop_time_ms=packet.stop_time_ms,
            )
        )

    def _clear_grid(self) -> None:
        self._pending_grid_size = 0
        self.grid_positions.clear()

    def _read_grid(self, cars: list[CompCar]) -> None:
        """Take the places of the whole field while it is still on the grid.

        LFS says place 0 for every car during the first second, and tells a
        large field in several packets. So this waits for all the places,
        but only until the first car moves off.
        """
        if any(car.lap != 1 or car.speed_ms > _GRID_SPEED_MS for car in cars):
            self._pending_grid_size = 0
            return
        size = self._pending_grid_size
        if {car.position for car in cars} != set(range(1, size + 1)) or len(cars) != size:
            return
        if not any(
            car.info & (CCI_LAG | CCI_OOB | CCI_RETIRED)
            or not car.player_id
            or self.pit_lane.get(car.player_id)
            for car in cars
        ):
            self._pending_grid_size = 0
            self.grid_positions = {car.player_id: car.position for car in cars}

    def _on_mci(self, packet: InSimMCI) -> None:
        # LFS caps IS_MCI at 16 cars per packet; with >16 cars on
        # track the server emits multiple back-to-back packets to
        # cover everyone. Naively storing the last packet drops
        # earlier batches and silently hides the view car whenever
        # it falls outside the surviving batch — exactly the bug
        # where the radar and gap-to-ahead/behind freeze after
        # joining a 40-car kart server. Merge by PLID so the
        # exposed snapshot always reflects the full grid.
        now_t = time.monotonic()
        # In a pause or a slow replay the interval is not one of our clock.
        at = self._car_times.heard(now_t, self.cars_every_s if self.game_pace == 1.0 else 0.0)
        for car in packet.cars:
            plid = int(car.player_id)
            # A late position cannot bring back a garaged or departed entry.
            if plid not in self.tele_pits and plid not in self._vacated_slots:
                previous = self._mci_cars_by_plid.get(plid)
                changed = car.info ^ (previous[0].info if previous else 0)
                if changed & CCI_YELLOW or (plid == self.view_player_id and changed & CCI_BLUE):
                    self.alert_changed.set()
                self._mci_cars_by_plid[plid] = (car, at)
        # Drop entries that haven't refreshed in 2 s (driver left,
        # was kicked, lost connection). 2 s is generous relative to
        # the 100 ms MCI cadence so a couple of dropped packets
        # don't evict still-on-track cars.
        stale = [
            plid for plid, (_, t) in self._mci_cars_by_plid.items() if now_t - t > _MCI_STALE_S
        ]
        for plid in stale:
            self._mci_cars_by_plid.pop(plid, None)
        self.last_mci = InSimMCI(cars=[car for car, _ in self._mci_cars_by_plid.values()])
        if self._pending_grid_size:
            self._read_grid(self.last_mci.cars)

    def _on_new_connection(self, packet: InSimNewConnection) -> None:
        if self._local_driver_id is not None and packet.flags & _NCN_REMOTE:
            driver = self.players.get(self._local_driver_id)
            if driver and driver.connection_id == packet.connection_id:
                self._forget_driver_stop(driver.player_id)
        self.connections[packet.connection_id] = packet
        for plid, entry in self._entries.items():
            if not entry.handovers:
                continue
            player = self.players.get(plid)
            if player is None or player.connection_id != packet.connection_id:
                continue
            if entry.waiting_for is not None or (
                not player.player_name.strip() and not player.player_type & PTYPE_AI
            ):
                player.player_name = packet.player_name
                player.name_runs = packet.name_runs

    def _on_connection_left(self, packet: InSimConnectionLeft) -> None:
        # A late IS_PLL or takeover may still be pending for this connection.
        self._unconfirmed_owners.update(
            plid for plid, p in self.players.items() if p.connection_id == packet.connection_id
        )
        if self._local_driver_id is not None:
            driver = self.players.get(self._local_driver_id)
            if driver is not None and driver.connection_id == packet.connection_id:
                self._forget_private_stop(self._local_driver_id)
                self._local_driver_id = None
        self.connections.pop(packet.connection_id, None)
        self.selected_cars.pop(packet.connection_id, None)
        self.interface_mode.pop(packet.connection_id, None)

    def _on_rename(self, packet: InSimConnPlayerRename) -> None:
        connection = self.connections.get(packet.connection_id)
        if connection is not None:
            connection.player_name = packet.player_name
            connection.name_runs = packet.name_runs
        # The connection's own car carries its name; its AI drivers do not.
        for player in self.players.values():
            if player.connection_id == packet.connection_id and not player.player_type & PTYPE_AI:
                player.player_name = packet.player_name
                player.name_runs = packet.name_runs
                player.plate = packet.plate

    def _on_selected_car(self, packet: InSimSelectedCar) -> None:
        self.selected_cars[packet.connection_id] = packet.car_name

    def _on_mods_allowed(self, packet: InSimModsAllowed) -> None:
        self.allowed_mods = packet.mod_ids

    def _on_pit_lane(self, packet: InSimPitLane) -> None:
        if packet.player_id in self.tele_pits or packet.player_id in self._vacated_slots:
            return
        # A drive-through can span the line without counting as a stop.
        self._break_stint(packet.player_id)
        if packet.player_id == self.view_player_id:
            was_in = bool(self.pit_lane.get(packet.player_id))
            if was_in != (packet.fact != PITLANE_EXIT):
                self.alert_changed.set()
        self.pit_lane[packet.player_id] = packet.fact
        if packet.fact == PITLANE_EXIT:
            self._end_unconfirmed_repair(packet.player_id)
        else:
            self._interrupted_pits.discard(packet.player_id)

    def _end_unconfirmed_repair(self, plid: int) -> None:
        # A pit exit or timing crossing shows the car has moved on. Without
        # IS_PSF the outcome is unknown. A confirmed repair stays visible.
        self._interrupt_stop(plid)
        events = self._driver_events.get(plid)
        if events is not None and events.repaired_until is None:
            events.zones = ()

    def _on_vote_action(self, packet: InSimVoteAction) -> None:
        self.last_vote_action = packet.action

    def _on_car_contact(self, packet: InSimCarContact) -> None:
        self.car_contacts.append(packet)
        self._note_incident(
            "contact", packet.closing_speed_ms, packet.a.player_id, packet.b.player_id
        )

    def _on_finish(self, packet: InSimFinish) -> None:
        self.finishes[packet.player_id] = packet
        self._retired_finishes.discard(packet.player_id)

    def _on_result(self, packet: InSimResult) -> None:
        self.results[packet.player_id] = packet

    def _on_take_over(self, packet: InSimTakeOverCar) -> None:
        plid = packet.player_id
        if (
            not plid
            or plid in self._vacated_slots
            or packet.old_connection_id == packet.new_connection_id
        ):
            return
        player = self.players.get(plid)
        entry = self._entries[plid]
        owner = player.connection_id if player else entry.waiting_for
        if owner == packet.new_connection_id:
            return  # Duplicate notification.
        # IS_TOC changes the UCID but carries no PType. Wait for the next
        # IS_NPL before trusting this slot again, even if the car swaps back.
        self._unconfirmed_owners.add(plid)
        self._roster_revision += 1
        self._forget_private_stop(plid)
        if self._local_driver_id == plid:
            self._local_driver_id = None
        if owner is not None and owner != packet.old_connection_id:
            return  # A different occupant: check ownership without inventing a handover.
        outgoing = player or self.connections.get(packet.old_connection_id)
        entry.handovers += 1
        entry.previous = (outgoing.player_name.strip() or None) if outgoing else None
        entry.previous_runs = outgoing.name_runs if outgoing else ()
        entry.waiting_for = packet.new_connection_id
        entry.lap = None
        cached = self._mci_cars_by_plid.get(plid)
        if cached and time.monotonic() - cached[1] <= _MCI_STALE_S:
            car = cached[0]
            if car.lap > 0 and not car.info & (CCI_LAG | CCI_RETIRED):
                entry.lap = car.lap

        self._break_stint(plid)
        events = self._driver_events.get(plid)
        if events:
            events.incidents.clear()  # Keep the car's repair, not the driver's incident.
        self.driver_swaps.append(packet)
        # The car now belongs to another connection: a later rename of the
        # old one must not touch it, and one of the new driver must.
        if player is not None:
            player.connection_id = packet.new_connection_id
            driver = self.connections.get(packet.new_connection_id)
            player.name_runs = driver.name_runs if driver is not None else ()
            player.player_name = driver.player_name if driver is not None else ""
            player.plate = ""
            player.fuel_pct = None

    def _on_penalty(self, packet: InSimPenalty) -> None:
        self.penalties[packet.player_id] = packet.new_penalty
        self.penalty_events.append(packet)

    def _on_flag(self, packet: InSimFlag) -> None:
        self.flag_events.append(packet)
        if packet.player_id in self.tele_pits or packet.player_id in self._vacated_slots:
            return
        slot = self.flag_state.setdefault(packet.player_id, {})
        if packet.player_id == self.view_player_id and bool(packet.off_on) != (packet.flag in slot):
            self.alert_changed.set()
        if packet.off_on:
            slot[packet.flag] = packet.car_behind
        else:
            slot.pop(packet.flag, None)

    def _on_player_flags(self, packet: InSimPlayerFlags) -> None:
        self.player_flags[packet.player_id] = packet.flags

    def _on_camera(self, packet: InSimCameraChange) -> None:
        self.camera[packet.player_id] = packet.camera

    def _on_interface_mode(self, packet: InSimInterfaceMode) -> None:
        self.interface_mode[packet.connection_id] = (
            packet.mode,
            packet.sub_mode,
            packet.sel_type,
        )

    def _on_car_state(self, packet: InSimCarStateChanged) -> None:
        self.car_state_events.append(packet)

    # -- export ---------------------------------------------------------------

    def snapshot(self) -> dict[str, object]:
        """The scalar facts of the session, for logs and CSV columns."""
        view_id = self.view_player_id
        view = self.players.get(view_id) if view_id is not None else None
        return {
            "lfs_version": self.lfs_version,
            "insim_version": self.insim_version,
            "track": self.track,
            "weather": self.weather,
            "wind": self.wind,
            "race_laps": self.race_laps,
            "qual_minutes": self.qual_minutes,
            "race_in_progress": self.race_in_progress,
            "view_player_id": self.view_player_id,
            "num_players": len(self.players),
            "view_player": view.car_name if view is not None else None,
            "view_lap_count": self.lap_count.get(view_id, 0) if view_id is not None else 0,
            "view_last_lap_ms": self.last_lap_ms.get(view_id) if view_id is not None else None,
            "host_flags": self.host_flags,
            "num_splits": self.num_splits,
            "insim_connected": self.connected,
            "session_generation": self.session_generation,
        }


_CONTEXT_HANDLERS: dict[type, Callable[[RaceContext, Any], None]] = {
    InSimVersion: RaceContext._on_version,
    InSimState: RaceContext._on_state,
    InSimRaceStart: RaceContext._on_race_start,
    InSimNewPlayer: RaceContext._on_new_player,
    InSimPlayerTelepit: RaceContext._on_player_telepit,
    InSimPlayerLeaves: RaceContext._on_player_leaves,
    InSimTiny: RaceContext._on_tiny,
    InSimLap: RaceContext._on_lap,
    InSimSplit: RaceContext._on_split,
    InSimHotLapValid: RaceContext._on_hot_lap_valid,
    InSimObjectHit: RaceContext._on_object_hit,
    InSimPit: RaceContext._on_pit,
    InSimPitStopFinish: RaceContext._on_pit_stop_finish,
    InSimMCI: RaceContext._on_mci,
    InSimNewConnection: RaceContext._on_new_connection,
    InSimConnectionLeft: RaceContext._on_connection_left,
    InSimConnPlayerRename: RaceContext._on_rename,
    InSimSelectedCar: RaceContext._on_selected_car,
    InSimModsAllowed: RaceContext._on_mods_allowed,
    InSimPitLane: RaceContext._on_pit_lane,
    InSimVoteAction: RaceContext._on_vote_action,
    InSimCarContact: RaceContext._on_car_contact,
    InSimFinish: RaceContext._on_finish,
    InSimResult: RaceContext._on_result,
    InSimTakeOverCar: RaceContext._on_take_over,
    InSimPenalty: RaceContext._on_penalty,
    InSimFlag: RaceContext._on_flag,
    InSimPlayerFlags: RaceContext._on_player_flags,
    InSimCameraChange: RaceContext._on_camera,
    InSimInterfaceMode: RaceContext._on_interface_mode,
    InSimCarStateChanged: RaceContext._on_car_state,
}


# Map packet type → parser (each takes the whole packet, header included).
_PACKET_PARSERS: dict[int, Callable[[bytes], object]] = {
    ISP_VER: InSimVersion.parse,
    ISP_TINY: InSimTiny.parse,
    ISP_STA: InSimState.parse,
    ISP_RIP: InSimReplayInfo.parse,
    ISP_RST: InSimRaceStart.parse,
    ISP_NCN: InSimNewConnection.parse,
    ISP_CNL: InSimConnectionLeft.parse,
    ISP_CPR: InSimConnPlayerRename.parse,
    ISP_NPL: InSimNewPlayer.parse,
    ISP_PLP: InSimPlayerTelepit.parse,
    ISP_PLL: InSimPlayerLeaves.parse,
    ISP_SLC: InSimSelectedCar.parse,
    ISP_MAL: InSimModsAllowed.parse,
    ISP_PLA: InSimPitLane.parse,
    ISP_CCH: InSimCameraChange.parse,
    ISP_CIM: InSimInterfaceMode.parse,
    ISP_CSC: InSimCarStateChanged.parse,
    ISP_PEN: InSimPenalty.parse,
    ISP_TOC: InSimTakeOverCar.parse,
    ISP_FLG: InSimFlag.parse,
    ISP_PFL: InSimPlayerFlags.parse,
    ISP_FIN: InSimFinish.parse,
    ISP_RES: InSimResult.parse,
    ISP_SMALL: InSimSmall.parse,
    ISP_LAP: InSimLap.parse,
    ISP_SPX: InSimSplit.parse,
    ISP_PIT: InSimPit.parse,
    ISP_PSF: InSimPitStopFinish.parse,
    ISP_HLV: InSimHotLapValid.parse,
    ISP_MCI: InSimMCI.parse,
    ISP_NLP: InSimNodeLap.parse,
    ISP_OBH: InSimObjectHit.parse,
    ISP_CON: InSimCarContact.parse,
}


async def read_packet(reader: asyncio.StreamReader) -> bytes:
    """Read one whole InSim packet.

    Raises ``asyncio.IncompleteReadError`` when LFS closes the connection
    and :class:`InSimProtocolError` when the stream is not InSim.
    """
    return await _read_packet_body(reader, await reader.readexactly(1))


async def _pit_replies(reader: asyncio.StreamReader, lines: tuple[str, ...]) -> tuple[str, ...]:
    """Keep only recognized system echoes for requested settings, never chat."""
    keys = [line.split()[1] for line in lines]
    answers = [""] * len(keys)
    remaining = list(range(len(keys)))
    try:
        async with asyncio.timeout(_PIT_REPLY_S):
            while remaining:
                packet = await read_packet(reader)
                if keys == ["cancel"] and packet[1] == ISP_STA and packet[2] == _PIT_FENCE:
                    break
                # IS_MSO, ReqI 0, UCID/PLID 0, MSO_SYSTEM, no player prefix.
                # MSOData can identify a local code page. Read ASCII echoes only.
                if (
                    not 12 <= len(packet) <= 136
                    or packet[1] != _ISP_MSO
                    or packet[2]
                    or any(packet[4:8])
                    or packet[-1]
                ):
                    continue
                wire = packet[8:].split(b"\0", 1)[0]
                if not _PIT_REPLY.fullmatch(wire):
                    continue
                value = wire.decode("ascii").lower().replace(",", ".")
                key = value.partition(" ")[0]
                for i in remaining:
                    if keys[i] == key:
                        answers[i] = value
                        remaining.remove(i)
                        break
    except (OSError, EOFError, InSimProtocolError):
        # A missing echo must not trigger a retry of an already sent plan.
        pass
    return tuple(answers)


async def _read_packet_body(reader: asyncio.StreamReader, header: bytes) -> bytes:
    # Since InSim 9 the Size byte holds the packet size divided by 4.
    size = header[0] * 4
    if size < 4:
        # No packet is shorter than its 4-byte header. Skipping the byte and
        # carrying on would read the rest of the stream out of step.
        raise InSimProtocolError("InSim stream out of sync (a packet with Size 0)")
    return header + await reader.readexactly(size - 1)


async def _close_writer(writer: asyncio.StreamWriter, *, goodbye: bool = False) -> None:
    """Close a connection; with ``goodbye``, tell LFS first.

    InSim.txt, "CLOSING InSim": "You can send this IS_TINY to close the
    InSim connection to your program: ReqI: 0 / SubT: TINY_CLOSE".
    """
    # asyncio.timeout, not asyncio.wait_for: on Python 3.11 wait_for can
    # swallow a cancellation of the caller that arrives as the wait ends.
    if goodbye and not writer.is_closing():
        try:
            writer.write(build_tiny_packet(TINY_CLOSE))
            async with asyncio.timeout(1.0):
                await writer.drain()
        except Exception as exc:
            _LOG.debug("InSim TINY_CLOSE not sent: %s", exc)
    try:
        writer.close()
        async with asyncio.timeout(1.0):
            await writer.wait_closed()
    except Exception as exc:
        _LOG.debug("InSim writer close failed: %s", exc)


@dataclass(frozen=True, slots=True)
class SpectatorCamera:
    """A local camera report plus the car IDs that are currently safe to select."""

    token: int = 0
    target: int | None = None
    view: int | None = None
    choices: frozenset[int] = frozenset()


@dataclass(frozen=True, slots=True)
class SpectatorReplay:
    """Replay controls for the in-memory spectator feed. Never expose RName."""

    token: int
    position_ms: int
    length_ms: int
    paused: bool
    busy: bool
    speed: float = 1.0

    def accepts(self, token: int, position_ms: int | None, paused: bool) -> bool:
        return (
            not self.busy
            and type(token) is int
            and token == self.token
            and type(paused) is bool
            and (
                (position_ms is None and paused != self.paused)
                or (type(position_ms) is int and 0 <= position_ms <= self.length_ms)
            )
        )


# Fixed wire packets only. Neither commands nor flag numbers come from a viewer.
_STATUS_PANELS = {
    NRM_NORMAL: struct.pack("<4B64s", 17, ISP_MST, 0, 0, b"/status none"),
    NRM_WHEEL_TEMPS: struct.pack("<4B64s", 17, ISP_MST, 0, 0, b"/status F9"),
    NRM_WHEEL_DAMAGE: struct.pack("<4B64s", 17, ISP_MST, 0, 0, b"/status F10"),
}
# /rt multiplies the clock of a replay, like F2 and F3 do inside LFS.
_REPLAY_SPEED = {
    speed: struct.pack("<4B64s", 17, ISP_MST, 0, 0, f"/rt {speed:g}".encode("ascii"))
    for speed in REPLAY_SPEEDS
}
_SHOW_2D = struct.pack("<4BHBB", 2, ISP_SFP, 0, 0, ISS_SHOW_2D, 1, 0)
_HIDE_2D = struct.pack("<4BHBB", 2, ISP_SFP, 0, 0, ISS_SHOW_2D, 0, 0)
# The free view of LFS draws buttons of its own over the picture: off for a shot.
_HIDE_FREE_BUTTONS = struct.pack("<4BHBB", 2, ISP_SFP, 0, 0, ISS_SHIFTU_NO_OPT, 1, 0)
_SHOW_FREE_BUTTONS = struct.pack("<4BHBB", 2, ISP_SFP, 0, 0, ISS_SHIFTU_NO_OPT, 0, 0)
# LFS says it is in the free view in the IS_STA that follows the first IS_CPP.
# After this long without it, somebody has left the free view from inside LFS.
_SHOT_ENTRY_S = 1.0
# Two reports of a car this far apart, in s, tell how fast it climbs: nearer they
# are one report in two pieces, and further apart something was missed.
_CLIMB_GAP_S = 0.03, 0.5


@dataclass(slots=True)
class _SpectatorHud:
    """The local panels borrowed for one uninterrupted viewing session."""

    session: tuple[int, str, bool]
    original: int
    was_hidden: bool
    mode: str = ""
    panel: int = NRM_NORMAL
    until: float = 0.0
    visibility_confirmed: bool = False
    playback_reset: bool = False

    @property
    def show(self) -> bool:
        return not self.was_hidden or self.mode != "off"

    def overridden(self, event: object) -> bool:
        # Observe every local change, even if the user switches away and
        # back between two feed ticks. Other connections have their own UI.
        if isinstance(event, InSimInterfaceMode) and event.connection_id == 0:
            return event.mode == CIM_NORMAL and event.sub_mode != self.panel
        if isinstance(event, InSimState):
            if bool(event.flags & ISS_SHOW_2D) == self.show:
                self.visibility_confirmed = True
            else:
                return self.visibility_confirmed
        return False

    def select(
        self, writer: asyncio.StreamWriter, panel: int | None, visible: bool, now: float
    ) -> None:
        """Only change the local display. Never cycle through settings panels."""
        self.visibility_confirmed = self.show == visible
        if self.show and not visible:
            writer.write(_SHOW_2D)
        if panel != self.panel:
            writer.write(_STATUS_PANELS[self.panel])
        if not self.show and visible:
            writer.write(_HIDE_2D)
        self.until = now + (12.0 if self.panel == NRM_WHEEL_TEMPS else 6.0)


@dataclass(slots=True)
class _PlaybackRequest:
    req_i: int
    started_at: float
    camera: SpectatorCamera
    position_ms: int | None
    paused: bool
    cancelled: Callable[[], bool]
    verified_state: bool = False
    sample: InSimReplayInfo | None = None
    sent: bool = False


def _local_peer(writer: asyncio.StreamWriter | None) -> bool:
    """Check the connected socket rather than trusting a configured host name."""
    if writer is None or writer.is_closing():
        return False
    peer = writer.get_extra_info("peername")
    if not peer:
        return False
    try:
        return ipaddress.ip_address(peer[0]).is_loopback
    except ValueError:
        return False


class InSimClient:
    """Async InSim TCP client.

    :meth:`start` connects, sends IS_ISI and returns once LFS has answered
    with IS_VER and the InSim version has been checked, so the LFS version
    is in :attr:`context` from the first moment and a wrong port, a wrong
    admin password or an LFS too old to speak InSim 10 fail there, loudly.
    It then asks for the current state (IS_STA, connections, players and
    IS_RST) and keeps :attr:`context` up to date in the background.

    ``connect_retry_interval_s > 0`` makes :meth:`start` wait for LFS: a
    refused or unanswered connection is retried at that interval for as long
    as it takes. A host name that does not resolve is never retried.

    Once started, the client survives LFS going away. When the connection
    ends (LFS closed, ``/insim=0``, the network dropped, or 70 s of silence)
    it sets ``context.connected`` to false, logs a warning and, unless
    ``reconnect`` is false, connects again: first after
    ``reconnect_initial_delay_s``, doubling the delay after every failed
    attempt up to ``reconnect_max_delay_s``, logging each attempt. When the
    handshake succeeds again the context is reset
    (:meth:`RaceContext.reset_session`) and the state is requested anew.
    Only an LFS that speaks another InSim version ends the client for good:
    see :meth:`wait_closed` and :attr:`failure`.
    """

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = INSIM_DEFAULT_PORT,
        *,
        admin_password: str = "",
        request_mci: bool = False,
        request_hlv: bool = True,
        request_obh: bool = True,
        request_con: bool = True,
        mci_interval_ms: int = 100,
        client_name: str = "lfs-telemetry",
        connect_retry_interval_s: float = 0.0,
        connect_timeout_s: float = 5.0,
        handshake_timeout_s: float = 5.0,
        reconnect: bool = True,
        reconnect_initial_delay_s: float = 0.5,
        reconnect_max_delay_s: float = 10.0,
    ) -> None:
        self.host = host
        self.port = port
        self.admin_password = admin_password
        self.request_mci = request_mci
        self.request_hlv = request_hlv
        self.request_obh = request_obh
        self.request_con = request_con
        self.mci_interval_ms = mci_interval_ms
        self.client_name = client_name
        self.connect_retry_interval_s = float(connect_retry_interval_s)
        self.connect_timeout_s = float(connect_timeout_s)
        self.handshake_timeout_s = float(handshake_timeout_s)
        self.reconnect = bool(reconnect)
        self.reconnect_initial_delay_s = float(reconnect_initial_delay_s)
        self.reconnect_max_delay_s = float(reconnect_max_delay_s)

        self.context = RaceContext(cars_every_s=mci_interval_ms / 1000 if request_mci else 0.0)
        # The connection in use, if any, and the task that serves it and
        # replaces it when it drops.
        self._writer: asyncio.StreamWriter | None = None
        self._camera_key: tuple[object, ...] = ()
        self._camera_token = 0
        self._replay = InSimReplayInfo(None)
        self._replay_at = 0.0
        self._replay_token = 0
        self._playback: _PlaybackRequest | None = None
        # A failed search can also reset the grid. Only the matching final
        # IS_RIP confirms that a requested camera cut may follow this seek.
        self.confirmed_seek_ms: int | None = None
        self._playback_ids = itertools.cycle(range(_VERIFY_MENU + 1, 256))
        self._slowed: float | None = None  # a speed other than 1 set from here
        self._speed_at = 0.0
        self._skin_token = 0
        self._skin_status = ""
        self._skin_sent_at = 0.0
        self._skin_reload: InSimReplayInfo | None = None
        self._skin_got_state = False
        self._skin_rip: tuple[int, InSimReplayInfo] | None = None
        self._spectator_poll_at = 0.0
        self._spectator_mode: int | None = None
        self._hud: _SpectatorHud | None = None
        self._hud_overridden = ""
        self._hud_status = ""
        # A shot of ours that follows a car with the free view of LFS: the view
        # asked for, its car, when it was asked for and whether the next place
        # is a cut. See follow_shot.
        self._shot: tuple[int, int, float] | None = None
        self._shot_cut = False
        # The car of the shot as last reported: its height, when, and how fast it
        # was climbing by then. IS_MCI does not tell the last one.
        self._shot_climb: tuple[float, float, float] | None = None
        # The cameras beside the track that LFS is on, and those switched off on
        # each track, by the key of the camera. Whoever owns this client fills
        # the second one in and reads it back: see track_shot.
        self._track_cameras: TrackCameras | None = None
        self.track_cameras_off: dict[str, tuple[int, ...]] = {}
        # Entering or leaving the free view is several changes for LFS, which may
        # tell of them one by one: the camera as it was, where it is going and
        # since when, until LFS says it has arrived.
        self._camera_move: tuple[tuple[int | None, int | None], int, bool, int, float] | None = None
        self._task: asyncio.Task[None] | None = None
        # Created by the first call to events(): see there.
        self._queue: asyncio.Queue[object] | None = None
        self._parse_failures: dict[int, int] = {}

    # -- lifecycle ----------------------------------------------------------

    async def __aenter__(self) -> InSimClient:
        await self.start()
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.stop()

    async def start(self) -> None:
        """Connect to LFS and complete the handshake.

        Raises ``ValueError`` for settings that cannot be sent (before any
        network use), :class:`InSimConnectError` when LFS cannot be reached,
        :class:`InSimHandshakeError` when it does not answer IS_ISI and
        :class:`InSimVersionError` when it speaks another InSim version.
        """
        isi = self._isi_packet()
        reader, writer = await self._connect()
        version = await self._handshake(reader, writer, isi)
        _LOG.info(
            "[insim] connected to LFS %s %s at %s:%d (InSim %d)",
            version.version,
            version.product,
            self.host,
            self.port,
            version.insim_ver,
        )
        self._connected(version, writer)
        self._task = asyncio.get_running_loop().create_task(self._run(reader, writer, isi))
        self._task.add_done_callback(self._end_events)

    def _connected(self, version: InSimVersion, writer: asyncio.StreamWriter) -> None:
        """A handshake completed on ``writer``: take it into use."""
        self.context.update(version)
        self.context.connected = True
        self._writer = writer
        self._camera_key = ()
        self._replay = InSimReplayInfo(None)
        self._replay_token = 0
        self._playback = None
        self.confirmed_seek_ms = None
        self._slowed = None
        self._speed_at = 0.0
        self._skin_status = ""
        self._skin_reload = None
        self._skin_rip = None
        self._skin_got_state = False
        self._spectator_mode = None
        self._hud = None
        self._hud_overridden = ""
        self._hud_status = ""
        self._shot = None  # never held on a socket that did not ask for it
        self._camera_move = None
        self._spectator_poll_at = 0.0
        self._request_state(writer)

    @property
    def replay_ms(self) -> int | None:
        return self._replay.position_ms

    @property
    def replay_length_ms(self) -> int:
        return self._replay.length_ms

    @property
    def replay_seeking(self) -> bool:
        """A search may temporarily remove all drivers and thus the controls."""
        return (
            self.context.connected
            and self._playback is not None
            and self._playback.position_ms is not None
        )

    def replay_controls(self, now: float) -> SpectatorReplay | None:
        """Paused MPRs still have an IS_STA target and polled MCI positions."""
        replay, flags = self._replay, self.context.state_flags or 0
        if (
            self._spectator_mode is None
            or self._skin_reload
            or not self._replay_token
            or not replay.identity
            or replay.position_ms is None
            or not 0 <= replay.position_ms <= replay.length_ms
            or not replay.length_ms
            or flags & (ISS_MULTI | ISS_DIALOG | ISS_REPLAY | ISS_VIEW_OVERRIDE)
            or not _local_peer(self._writer)
            or not self.context.local_spectator
            or self.spectator_camera().target is None
        ):
            return None
        busy = self._playback is not None
        if not busy and (now - self._replay_at > 1.5 or bool(flags & ISS_PAUSED) != replay.paused):
            return None
        return SpectatorReplay(
            self._replay_token,
            replay.position_ms,
            replay.length_ms,
            replay.paused,
            busy,
            self.context.replay_speed,
        )

    def set_replay_speed(self, token: int, speed: float) -> bool:
        """Send one fixed command. IS_STA reports the speed that LFS is using."""
        now, writer = time.monotonic(), self._writer
        controls = self.replay_controls(now)
        if (
            writer is None
            or controls is None
            or controls.busy
            or type(token) is not int
            or controls.token != token
            or speed not in _REPLAY_SPEED
        ):
            return False
        writer.write(_REPLAY_SPEED[speed])
        writer.write(build_tiny_packet(TINY_SST, req_i=_REQ_I))
        self._slowed = None if speed == 1.0 else speed
        self._speed_at = now
        return True

    def release_replay_speed(self) -> None:
        """Do not leave the game in slow motion once nobody here controls it.

        A speed chosen inside LFS in the meantime belongs to the user.
        """
        slowed, self._slowed = self._slowed, None
        writer, reported_at = self._writer, self.context._state_at
        if (
            slowed is None
            or writer is None
            or self.replay_ms is None
            or not _local_peer(writer)
            or (
                self.context.replay_speed != slowed
                and reported_at is not None
                and reported_at > self._speed_at + _SPEED_SETTLES_S
            )
        ):
            return
        writer.write(_REPLAY_SPEED[1.0])
        writer.write(build_tiny_packet(TINY_SST, req_i=_REQ_I))
        self._speed_at = time.monotonic()

    def request_replay(
        self,
        token: int,
        position_ms: int | None,
        paused: bool,
        camera: SpectatorCamera,
        cancelled: Callable[[], bool],
    ) -> bool:
        """Verify the current game and replay before one local playback command."""
        self.confirmed_seek_ms = None
        now, writer = time.monotonic(), self._writer
        controls = self.replay_controls(now)
        if (
            writer is None
            or controls is None
            or not controls.accepts(token, position_ms, paused)
            or self.spectator_camera() != camera
            or cancelled()
        ):
            return False
        req_i = next(self._playback_ids)
        self._playback = _PlaybackRequest(req_i, now, camera, position_ms, paused, cancelled)
        writer.write(build_tiny_packet(TINY_SST, req_i=req_i))
        writer.write(build_tiny_packet(TINY_RIP, req_i=req_i))
        return True

    def skin_controls(self, now: float) -> tuple[int | None, str]:
        """A confirmation only applies to one paused position on this computer."""
        if self._skin_reload and now - self._skin_sent_at > (
            90 if self._skin_status == "sent" else 3
        ):
            self._skin_reload = None
            self._skin_status = "failed"
        flags = self.context.state_flags or 0
        if (
            self.replay_ms is None
            or self._playback
            or not self._replay.paused
            or not self.context.connected
            or self.context._state_at is None
            or not _local_peer(self._writer)
            or now - self._replay_at > 1.5
            or not flags & ISS_PAUSED
            or not flags & ISS_GAME
            or flags & (ISS_FRONT_END | ISS_REPLAY | ISS_DIALOG | ISS_MULTI)
        ):
            return None, ""
        return self._skin_token, "sent" if self._skin_reload else self._skin_status

    def request_replay_skins(self, token: int) -> bool:
        """One explicit local request. Never retry a potentially paid download."""
        now = time.monotonic()
        current, status = self.skin_controls(now)
        if (
            type(token) is not int
            or current != token
            or self._writer is None
            or self.replay_ms is None
            or status in ("sent", "accepted")
        ):
            return False
        try:
            build_replay_skins_packet(self._replay, _SKINS_REQ_I)
        except ValueError:
            return False
        self._skin_reload = self._replay
        self._skin_status, self._skin_sent_at = "checking", now
        # Confirm both the game mode and the exact replay again before
        # leaving playback. This must never take a driver out of a race.
        self._verify_skin_state(self._writer, _VERIFY_MPR)
        return True

    def _verify_skin_state(self, writer: asyncio.StreamWriter, req_i: int) -> None:
        self._skin_got_state = False
        self._skin_rip = None
        writer.write(build_tiny_packet(TINY_SST, req_i=req_i))
        writer.write(build_tiny_packet(TINY_RIP, req_i=req_i))

    def _skin_confirmation(
        self, req_i: int, error: int, event: InSimState | InSimReplayInfo
    ) -> None:
        """Wait for both replies to this phase, in either order. Never use a cached IS_STA."""
        if self._skin_status == "checking":
            expected = _VERIFY_MPR
        elif self._skin_status == "checking_menu":
            expected = _VERIFY_MENU
        else:
            return
        if isinstance(event, InSimState):
            # A change of mode invalidates the pair even if it is followed
            # by a late response from the previously selected game mode.
            if expected == _VERIFY_MPR:
                valid = self.skin_controls(time.monotonic())[0] is not None
            else:
                valid = bool(
                    event.flags & ISS_FRONT_END and not event.flags & (ISS_GAME | ISS_MULTI)
                )
            if not valid:
                self._skin_reload = None
                self._skin_status = "failed"
                return
            if req_i == expected:
                self._skin_got_state = True
        elif req_i == expected:
            self._skin_rip = error, event
        if self._skin_got_state and self._skin_rip:
            self._skin_reply(expected, *self._skin_rip)

    def _skin_reply(self, req_i: int, error: int, info: InSimReplayInfo) -> None:
        """LFS 0.8D only fetches skins when loading from the entry screen.

        A seek to the current time acknowledges the request without fetching
        anything. Never issue an entry command from a browser or a timed poll.
        """
        saved, writer = self._skin_reload, self._writer
        if not saved or not writer or not self.context.connected or not _local_peer(writer):
            return
        now = time.monotonic()
        flags = self.context.state_flags or 0
        if req_i == _SKINS_REQ_I and self._skin_status == "sent":
            self._skin_reload = None
            self._replay_status(info)
            self._skin_status = (
                "accepted" if error == 0 and info.identity == saved.identity else "failed"
            )
            self._spectator_poll_at = 0.0
            return
        # A race restart can invalidate an acknowledged IS_STA before IS_RIP arrives.
        if self.context._state_at is None or self.context._state_at < self._skin_sent_at:
            self._skin_reload = None
            self._skin_status = "failed"
            return
        if req_i == _VERIFY_MPR and self._skin_status == "checking":
            if (
                info == saved == self._replay
                and self.skin_controls(now)[0] is not None
                and now - self._skin_sent_at < 1
                and not flags & ISS_MULTI
            ):
                self._skin_status = "menu"
                # This operation only ever issues the fixed local entry command.
                writer.write(struct.pack("<BBBB64s", 17, ISP_MST, 0, 0, b"/entry"))
                return
        elif req_i == _VERIFY_MENU and self._skin_status == "checking_menu":
            if (
                error == _RIP_NOT_REPLAY
                and flags & ISS_FRONT_END
                and not flags & (ISS_GAME | ISS_MULTI)
                and now - self._skin_sent_at < 3
            ):
                self._replay_status(info)
                self._skin_status = "sent"
                writer.write(build_replay_skins_packet(saved, _SKINS_REQ_I))
                return
        else:
            return
        self._skin_reload = None
        self._skin_status = "failed"

    def _finish_playback(self, result: InSimReplayInfo | None = None) -> None:
        """A search can move even if interrupted. Rebuild timing from fresh packets."""
        request, self._playback = self._playback, None
        self._spectator_poll_at = 0.0
        if not request or not request.sent:
            return
        if result is None:
            # Missing/failed replies never count as a successful move. Read
            # the real position and roster again instead of retrying.
            # Keep only the identity for token continuity if it is still
            # the same MPR. Neither the old nor the requested clock is true.
            self._replay = dataclasses.replace(self._replay, position_ms=None)
            self._refresh_spectator(positions=True)
            return
        self._replay_status(result, seek=request.position_ms is not None)
        if request.position_ms is not None and not request.cancelled():
            self.confirmed_seek_ms = request.position_ms
        if request.position_ms is None and self._writer:
            self._writer.write(build_tiny_packet(TINY_SST, req_i=_REQ_I))

    def _playback_reply(self, req_i: int, event: InSimState | InSimReplayInfo) -> None:
        request, writer = self._playback, self._writer
        if request is None:
            return
        # An intervening game or driver change invalidates both probes,
        # even if a delayed IS_STA then restores the previous fields.
        if (
            not request.sent
            and isinstance(event, InSimState)
            and (
                self.spectator_camera() != request.camera
                or event.flags & (ISS_MULTI | ISS_DIALOG | ISS_REPLAY | ISS_VIEW_OVERRIDE)
                or bool(event.flags & ISS_PAUSED) != self._replay.paused
            )
        ):
            self._finish_playback()
            return
        if request.req_i != req_i:
            return
        now = time.monotonic()
        if request.sent:
            if isinstance(event, InSimReplayInfo):
                # Only RIP_OK and RIP_ALREADY carry a usable MPR report.
                if (
                    event.position_ms is not None
                    and 0 <= event.position_ms <= self.replay_length_ms
                    and event.identity == self._replay.identity
                    and event.length_ms == self.replay_length_ms
                    and event.paused == request.paused
                    and now - request.started_at <= _PLAYBACK_TIMEOUT_S
                ):
                    self._finish_playback(event)
                else:
                    self._finish_playback()
            return
        if isinstance(event, InSimState):
            request.verified_state = True
        else:
            request.sample = event
        sample = request.sample
        if not request.verified_state or sample is None:
            return
        if (
            writer is None
            or now - request.started_at > _PLAYBACK_VERIFY_S
            or self.replay_controls(now) is None
            or self.spectator_camera() != request.camera
            or sample.identity != self._replay.identity
            or sample.length_ms != self.replay_length_ms
            or sample.position_ms is None
            or sample.position_ms > self.replay_length_ms
            or sample.paused != self._replay.paused
            or sample.paused != bool((self.context.state_flags or 0) & ISS_PAUSED)
            or (sample.paused and sample.position_ms != self.replay_ms)
            or request.cancelled()
        ):
            self._finish_playback()
            return
        # A pause uses the just-confirmed clock, never a UI sample from
        # half a second ago. Assign a new ReqI so late probes cannot finish it.
        destination = sample.position_ms if request.position_ms is None else request.position_ms
        request.req_i = next(self._playback_ids)
        request.started_at = now
        request.sent = True
        writer.write(build_replay_packet(destination, request.paused, request.req_i))

    def poll_spectator(self, now: float) -> None:
        """Only the direct Observer connection asks for replay metadata.

        A paused MPR stops periodic MCI but still answers TINY_MCI. Refresh
        positions well within the normal two-second freshness window, even
        if the viewer first connected with the replay already paused.
        """
        writer = self._writer
        if writer is None or not self.context.connected:
            return
        self._watch_shot(now)
        mode = (self.context.state_flags or 0) & (ISS_GAME | ISS_PAUSED | ISS_FRONT_END)
        request = self._playback
        if request:
            limit = _PLAYBACK_TIMEOUT_S if request.sent else _PLAYBACK_VERIFY_S
            if now - request.started_at < limit and (request.sent or not request.cancelled()):
                return
            self._finish_playback()
        if self._skin_reload:
            # /entry takes effect on a later game frame. A query sent with
            # the command still describes the very replay we are leaving.
            if (
                self._skin_status == "menu"
                and mode & ISS_FRONT_END
                and now - self._skin_sent_at >= 0.25
            ):
                self._skin_status = "checking_menu"
                self._verify_skin_state(writer, _VERIFY_MENU)
            return
        if mode == self._spectator_mode and now < self._spectator_poll_at:
            return
        self._spectator_mode = mode
        self._spectator_poll_at = now + (0.5 if self.replay_ms is not None else 2.0)
        writer.write(build_tiny_packet(TINY_RIP, req_i=_REQ_I))
        # The answer sent along with /rt can still describe the frame before it.
        reported_at = self.context._state_at
        if self._speed_at and (
            reported_at is None or reported_at <= self._speed_at + _SPEED_SETTLES_S
        ):
            writer.write(build_tiny_packet(TINY_SST, req_i=_REQ_I))
        if mode & ISS_PAUSED and mode & ISS_GAME:
            writer.write(build_tiny_packet(TINY_MCI, req_i=_REQ_I))

    def _replay_status(self, info: InSimReplayInfo, *, seek: bool = False) -> None:
        """An MPR rewind can replay timing packets without sending IS_RST."""
        previous, self._replay = self._replay, info
        self._replay_at = time.monotonic()
        changed = info.identity != previous.identity or info.length_ms != previous.length_ms
        if changed:
            self._playback = None
            self._replay_token = next(_CAMERA_TOKENS) if info.identity else 0
        if previous != info:
            self._skin_token = next(_CAMERA_TOKENS)
            if not self._skin_reload:
                self._skin_status = ""
        if previous.position_ms is None or (
            not seek
            and not changed
            and info.position_ms is not None
            and info.position_ms >= previous.position_ms
        ):
            return
        self._refresh_spectator(positions=self.replay_ms is not None)

    def _refresh_spectator(self, *, positions: bool, race_start: bool = False) -> None:
        """Discard the old positions and owners before requesting another grid."""
        self.confirmed_seek_ms = None
        writer, ctx = self._writer, self.context
        if writer is None or not ctx.connected:
            return
        if race_start:
            # The incoming IS_RST itself clears race timing and advances the epoch.
            ctx._clear_players()
            ctx.connections.clear()
        else:
            version = ctx.lfs_version, ctx.lfs_product, ctx.insim_version
            ctx.reset_session()
            ctx.lfs_version, ctx.lfs_product, ctx.insim_version = version
            ctx.connected = True
        self._request_state(writer)
        if positions:
            writer.write(build_tiny_packet(TINY_MCI, req_i=_REQ_I))

    def _spectator_track(self, event: InSimState | InSimRaceStart) -> None:
        """Either IS_STA or a spontaneous IS_RST can be first on a new circuit."""
        if not self.context.track or event.track == self.context.track:
            return
        if isinstance(event, InSimRaceStart) and event.req_i:
            return  # A reply to TINY_RST may still describe the previous track.
        self._replay = InSimReplayInfo(None)
        self._playback = None
        self._replay_token = 0
        self._spectator_poll_at = 0.0
        self._refresh_spectator(
            positions=bool(event.track), race_start=isinstance(event, InSimRaceStart)
        )

    def spectator_camera(self) -> SpectatorCamera:
        """Return confirmed IS_STA facts without guessing from a local player.

        Seeing another car does not prove that the local driver is spectating.
        Wait for all IS_NPL records, including after a takeover. Local AI cars
        are safe to watch. The free view is somebody else's, and no camera of
        ours, unless it holds a shot asked for here: that shot is then the view.
        """
        ctx, now = self.context, time.monotonic()
        flags = ctx.state_flags or 0
        shot, move = self._shot, self._camera_move
        current = bool(
            ctx.connected
            and flags & ISS_GAME
            and not flags & ISS_FRONT_END
            and (shot is not None or move is not None or not flags & ISS_SHIFTU)
            and ctx._state_at is not None
            and now - ctx._state_at <= 2 * _STATE_REFRESH_INTERVAL_S
        )
        view = ctx.in_game_cam if current else None
        if view is not None and not VIEW_FOLLOW <= view <= VIEW_CUSTOM:
            view = None
        if current and shot is not None and flags & ISS_SHIFTU:
            view = shot[0]
        before = None
        if move is not None:
            was, plid, free, cam, since = move
            arrived = (
                ctx._reported_view_id == plid
                and bool(flags & ISS_SHIFTU) == free
                and (free or cam in (CAMERA_KEEP, ctx.in_game_cam))
            )
            if arrived or not current or now - since > _SHOT_ENTRY_S:
                self._camera_move = None
            else:
                before = was
        cars = frozenset(
            plid
            for plid, (car, seen) in ctx._mci_cars_by_plid.items()
            if current
            and 0 < plid < 255
            and plid in ctx.players
            and now - seen <= _MCI_STALE_S
            and not car.info & (CCI_LAG | CCI_RETIRED)
        )
        target = ctx._reported_view_id if ctx._reported_view_id in cars else None
        if before is not None and before[0] in cars:
            # Half way there is no camera anybody chose: it is still the one it was.
            target, view = before
        if (
            not _local_peer(self._writer)
            or flags & (ISS_PAUSED | ISS_DIALOG | ISS_REPLAY | ISS_VIEW_OVERRIDE)
            or not ctx.local_spectator
        ):
            cars = frozenset()
        key = (
            ctx.session_generation,
            ctx._roster_revision,
            ctx.track,
            ctx.race_in_progress,
            bool(cars),
        )
        if key != self._camera_key:
            self._camera_key = key
            self._camera_token = next(_CAMERA_TOKENS)
        return SpectatorCamera(self._camera_token, target, view, cars)

    @property
    def spectator_hud_status(self) -> str:
        """The operator mode currently in effect, or empty when control has been yielded."""
        return self._hud_status

    def update_spectator_hud(self, active: bool, now: float, mode: str = "cycle") -> None:
        """Manage tyres and damage on the direct spectator feed's InSim loop.

        A local change takes precedence until an explicit mode change or
        reactivation. Never restore a previous session's display on a different
        socket, in a menu or after the spectator has become a driver.
        """
        if type(active) is not bool or type(mode) is not str or mode not in SPECTATOR_HUD_MODES:
            return
        self._hud_status = ""
        if not active or self._hud_overridden != mode:
            self._hud_overridden = ""
        if self._hud_overridden or (not active and self._hud is None):
            return
        try:
            self._apply_spectator_hud(active, now, mode)
        except OSError:
            # A socket may close between checking its peer and writing.
            # Never retry this command on a replacement connection.
            self._hud = None
            self._hud_overridden = mode if active else ""
            self._hud_status = ""
            _LOG.debug("Spectator display unavailable during disconnect")

    def _apply_spectator_hud(self, active: bool, now: float, mode: str) -> None:
        ctx, writer = self.context, self._writer
        flags = ctx.state_flags or 0
        if (
            self._spectator_mode is None
            or writer is None
            or not _local_peer(writer)
            or not ctx.track
            or not flags & ISS_GAME
            or flags & (ISS_FRONT_END | ISS_REPLAY)
            or not ctx.local_spectator
        ):
            self._hud = None
            return
        # A first TINY_RIP reply can identify the MPR after the first video
        # tick. Changing replays or rewinding advances the generation instead.
        session = (ctx.session_generation, ctx.track, bool(flags & ISS_MULTI))
        hud = self._hud
        if hud and hud.session != session:
            self._hud = None
            return
        local = ctx.interface_mode.get(0)
        if (
            flags & (ISS_DIALOG | ISS_TEXT_ENTRY | ISS_SHIFTU | ISS_VIEW_OVERRIDE)
            or (local is not None and local[0] != CIM_NORMAL)
            or self._playback
            or self._skin_reload
        ):
            return
        camera = self.spectator_camera()
        if camera.target is None or camera.view is None:
            return
        panel = local[1] if local is not None else None
        visible = bool(flags & ISS_SHOW_2D)
        if panel is not None and panel not in _STATUS_PANELS:
            self._hud = None
            return
        if not active or flags & ISS_PAUSED:
            if hud is not None:
                self._hud = None
                # Only undo the changes LFS still reports as ours.
                if panel == hud.panel and panel != hud.original:
                    writer.write(_STATUS_PANELS[hud.original])
                if hud.was_hidden and hud.show and visible and hud.visibility_confirmed:
                    writer.write(_HIDE_2D)
            return
        if camera.target not in camera.choices:
            return
        if hud is None:
            # There is no TINY request for IS_CIM. An MPR can first report
            # the local interface when our first /status changes the panel.
            hud = self._hud = _SpectatorHud(session, panel or NRM_NORMAL, not visible)
        elif mode != hud.mode and (
            not hud.visibility_confirmed or (panel is not None and panel != hud.panel)
        ):
            # A rapid second click must not make the first acknowledgement
            # look like a manual override. Wait for the pending display.
            return
        self._hud_status = mode
        if mode != hud.mode or hud.playback_reset:
            hud.playback_reset = False
            hud.mode = mode
            hud.panel = {"off": NRM_NORMAL, "damage": NRM_WHEEL_DAMAGE}.get(mode, NRM_WHEEL_TEMPS)
            hud.select(writer, panel, visible, now)
            return
        # A command is not an acknowledgement. Do not retry an unconfirmed
        # switch or use a late tick to send multiple changes in succession.
        if mode != "cycle" or not visible or panel != hud.panel or now < hud.until:
            return
        hud.panel = NRM_WHEEL_DAMAGE if hud.panel == NRM_WHEEL_TEMPS else NRM_WHEEL_TEMPS
        hud.select(writer, panel, visible, now)

    def set_spectator_camera(self, previous: SpectatorCamera, plid: int, view: int) -> bool:
        """Write one camera change on the client loop. Never replay it after reconnecting.

        A view of LFS is one IS_SCC. A shot that follows the car starts here and
        is held by every IS_MCI that comes after; ``CAMERA_KEEP`` keeps the one on
        air on the new car, and a view of LFS ends it.
        """
        camera = self.spectator_camera()
        if (
            self._writer is None
            or self._playback
            or camera.token != previous.token
            or camera.target != previous.target
            or camera.view != previous.view
            or plid not in camera.choices
        ):
            return False
        held = self._shot
        kept = held[0] if held and view == CAMERA_KEEP else None
        shot = view if view in OWN_SHOTS else kept
        if shot == SHOT_TRACK and not self._cameras_beside():
            return False
        now = time.monotonic()
        if shot is None:
            packet = build_scc_packet(plid, view)
            if held:
                self._camera_move = (camera.target, camera.view), plid, False, view, now
                self._end_shot(plid, view)
            else:
                self._writer.write(packet)
            return True
        if plid != camera.target:
            # The car of LFS too: its name, its place in the list and what IS_STA says.
            self._writer.write(build_scc_packet(plid))
        if not held:
            self._camera_move = (camera.target, camera.view), plid, True, CAMERA_KEEP, now
            self._writer.write(_HIDE_FREE_BUTTONS)
        self._shot, self._shot_cut = (shot, plid, now), True
        placed = self.context._mci_cars_by_plid.get(plid)
        if placed:
            self._hold_shot(placed[0])
        return True

    def _hold_shot(self, car: CompCar) -> None:
        """Put the eye of the shot where this report of its car asks for it."""
        shot, writer = self._shot, self._writer
        if shot is None or writer is None or car.player_id != shot[1] or car.info & CCI_LAG:
            return
        # LFS may have left the free view since its state was last looked at
        # (it obeys ESC between two moves of its camera): the place of this
        # report would put it back there, against whoever pressed the key.
        self._watch_shot(time.monotonic())
        if self._shot is None:
            return
        still = bool((self.context.state_flags or 0) & ISS_PAUSED)
        if shot[0] != SHOT_TRACK:
            writer.write(
                shot_packet(
                    car, shot[0], cut=self._shot_cut, climb_ms=self._climb(car), still=still
                )
            )
        elif cameras := self._cameras_beside():
            writer.write(cameras.packet(car, time.monotonic(), cut=self._shot_cut, still=still))
        else:
            self._end_shot()  # another track was loaded, and it has no cameras
        self._shot_cut = False

    def _climb(self, car: CompCar) -> float:
        """How fast the car of the shot gains height, in m/s, from its last two reports.

        Half of what it was and half of what these two say: a report comes a few
        milliseconds early or late. Nothing is known of a car just cut to.
        """
        now, before = time.monotonic(), self._shot_climb
        climb = 0.0
        if (
            before is not None
            and not self._shot_cut
            and _CLIMB_GAP_S[0] < now - before[1] < _CLIMB_GAP_S[1]
        ):
            climb = (before[2] + (car.z_m - before[0]) / (now - before[1])) / 2
        self._shot_climb = car.z_m, now, climb
        return climb

    def _cameras_beside(self) -> TrackCameras:
        """The cameras of the track that LFS is on, worked out when it changes."""
        track = self.context.track or ""
        cameras = self._track_cameras
        if cameras is None or cameras.track != track:
            cameras = track_cameras(track, self.track_cameras_off.get(track, ()))
            self._track_cameras = cameras
        return cameras

    def track_cameras(self) -> tuple[str, int, tuple[int, ...]]:
        """The track, how many of its cameras work and which are switched off."""
        cameras = self._cameras_beside()
        return cameras.track, cameras.counts[0], cameras.off

    def change_track_cameras(self, change: str) -> bool:
        """Do without the camera on air on this track ("off"), or use them all again ("all").

        A camera with a wall or a tree in front of it is no use on that track,
        whoever watches: what is switched off is kept for the next time.
        """
        cameras, shot = self._cameras_beside(), self._shot
        if change == "all":
            done = cameras.bring_back()
        else:
            done = (
                change == "off"
                and shot is not None
                and shot[0] == SHOT_TRACK
                and cameras.switch_off()
            )
        if done:
            self.track_cameras_off[cameras.track] = cameras.off
        return done

    def _watch_shot(self, now: float) -> None:
        """Give the free view back when LFS says it is no longer in it.

        Measured in LFS 0.8D, with the key of the keyboard: it ignores ESC while
        it moves its camera to a place it was given a time to reach, so not
        while a shot is held at the pace of the game, and obeys it between two
        moves, as in a pause. The next place would bring the free view back,
        against whoever is at the keyboard.
        """
        shot = self._shot
        if (
            shot is not None
            and now - shot[2] > _SHOT_ENTRY_S
            and not (self.context.state_flags or 0) & ISS_SHIFTU
        ):
            self._shot = None
            self._write_quietly(_SHOW_FREE_BUTTONS)

    def _end_shot(self, plid: int = CAMERA_KEEP, view: int = CAMERA_KEEP) -> None:
        """Leave the free view for a car view, the one it was in unless told another."""
        if self._shot is None:
            return
        self._shot = None
        self._write_quietly(
            _SHOW_FREE_BUTTONS
            + build_cpp_packet(0, 0, 0, 0, 0, 0, 0, free=False, plid=plid, view=view)
        )

    def release_shot(self) -> bool:
        """Do not leave LFS in a free view that nobody will move again. True when a shot was on air."""
        held = self._shot is not None
        self._end_shot()
        return held

    def back_in_a_car_view(self) -> bool:
        """Whether LFS says it is in a view of a car, where its panels can be given back.

        It says so a moment after being told to leave the free view of a shot
        (measured in LFS 0.8D: some 40 ms).
        """
        local = self.context.interface_mode.get(0)
        in_free_view = (self.context.state_flags or 0) & ISS_SHIFTU
        return not in_free_view and (local is None or local[0] == CIM_NORMAL)

    def _write_quietly(self, data: bytes) -> None:
        writer = self._writer
        if writer is None:
            return
        try:
            writer.write(data)
        except OSError:
            # A socket may close between two writes: nothing to give back then.
            _LOG.debug("Camera unavailable during disconnect")

    @classmethod
    async def send_pit_plan(
        cls,
        lines: tuple[str, ...],
        *,
        port: int,
        plid: int,
        track: str,
        mode: str,
        is_current: Callable[[], bool],
        car: str | None = None,
        on_reply: Callable[[tuple[str, ...]], None] | None = None,
    ) -> bool:
        """Send already validated instructions once, never on a reconnecting client.

        IS_MST addresses the local player implicitly. Verify the actual driver
        on this socket, then check Studio's grant again immediately before the
        single write. Success means sent, not confirmation of the settings.
        """
        if type(mode) is not str or type(track) is not str or not track:
            return False
        race = {"practice": 0, "race": 1, "qualifying": 2}.get(mode)
        if (
            type(port) is not int
            or not 1 <= port <= 65535
            or type(plid) is not int
            or not 1 <= plid < 255
            or (car is not None and (type(car) is not str or not car))
            or race is None
            or type(lines) is not tuple
            or not 1 <= len(lines) <= 32
            or any(type(s) is not str or len(s) > 63 or not _PIT_LINE.fullmatch(s) for s in lines)
            or (len(lines) > 1 and "/pitins cancel" in lines)
            or is_current() is not True
        ):
            return False
        # A separate, NUL-terminated IS_MST per instruction. Check the entire
        # batch before opening the connection, with no free-form chat path.
        packets = b"".join(
            struct.pack("<4B64s", 17, ISP_MST, 0, 0, s.encode("ascii")) for s in lines
        )
        client = cls(
            "127.0.0.1",
            port,
            client_name="LFSRE Pit",
            request_hlv=False,
            request_obh=False,
            request_con=False,
            reconnect=False,
        )
        # Use the caller's event loop. There is no background reader, queue,
        # connection retry or state shared with telemetry or the spectator.
        async with asyncio.timeout(_PIT_VERIFY_S) as pending:
            reader, writer = await client._open_connection()
            try:
                if not _local_peer(writer):
                    return False
                version = await client._exchange_versions(reader, writer, client._isi_packet())
                client._connected(version, writer)
                writer.write(build_tiny_packet(TINY_MCI, req_i=_REQ_I))
                if not await client._verify_pit_driver(reader, writer, plid, track, race, car):
                    return False
                if not _local_peer(writer) or reader.at_eof() or is_current() is not True:
                    return False
                writer.write(packets)
                fence = lines == ("/pitins cancel",)
                if fence:
                    # Cancellation has no MSO echo. Wait for a later state
                    # response so LFS can process them before the socket closes.
                    writer.write(build_tiny_packet(TINY_SST, req_i=_PIT_FENCE))
                await writer.drain()
                if on_reply is not None or fence:
                    pending.reschedule(None)
                    replies = await _pit_replies(reader, lines)
                    if on_reply is not None and is_current() is True:
                        on_reply(replies)
                return True
            finally:
                await _close_writer(writer, goodbye=client.context.connected)

    async def _verify_pit_driver(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        plid: int,
        track: str,
        race: int,
        car: str | None,
    ) -> bool:
        """Require a matching roster, position and a fresh live-game reply."""
        ctx = self.context
        verifying = state_ok = live_ok = False
        multiplayer = None
        probe = _REQ_I + 1
        while True:
            packet = await read_packet(reader)
            _, kind, req, data = packet[:4]
            self._dispatch(packet)
            if (
                self._parse_failures
                or ctx.session_generation
                or plid in ctx._unconfirmed_owners
                or plid in ctx.tele_pits
                or plid in ctx._pending_pits
                or ctx.has_finished(plid)
                or ctx.player_flags.get(plid, 0) & PIF_INPITS
                or (kind == ISP_MCI and req != _REQ_I)
                or (kind == ISP_TINY and data in (TINY_REN, TINY_CLR, TINY_MPE))
                or (kind in (ISP_PLL, ISP_PLP, ISP_PSF, ISP_TOC) and data == plid)
                or (verifying and kind == ISP_NPL and data == plid)
            ):
                return False
            if kind == ISP_STA:
                flags = ctx.state_flags or 0
                if (
                    ctx.track != track
                    or ctx.race_in_progress != race
                    or ctx._reported_view_id != plid
                    or not flags & ISS_GAME
                    or flags & (ISS_DIALOG | ISS_TEXT_ENTRY | ISS_SHIFTU | ISS_VIEW_OVERRIDE)
                    or flags & (ISS_REPLAY | ISS_FRONT_END)
                    or (multiplayer is not None and multiplayer != flags & ISS_MULTI)
                    or ctx.in_game_cam is None
                    or not VIEW_FOLLOW <= ctx.in_game_cam <= VIEW_CUSTOM
                ):
                    return False
                multiplayer = flags & ISS_MULTI
                state_ok = verifying and req == probe
            if kind == ISP_RIP:
                # ISS_GAME also covers MPR. A paused practice session is
                # valid, but require RIP_NOT_REPLAY with no MPR or RName.
                if data != _RIP_NOT_REPLAY or packet[4] or packet[5] > 1 or packet[16]:
                    return False
                live_ok = verifying and req == probe
            player = ctx.players.get(plid)
            # LFS can reuse a PLID before the next Studio snapshot arrives.
            # Check the model on this fresh connection whenever the plan has one.
            if player and (
                player.req_i != _REQ_I
                or player.player_type & (PTYPE_AI | PTYPE_REMOTE)
                or (car is not None and player.car_name != car)
            ):
                return False
            position = ctx._mci_cars_by_plid.get(plid)
            if position and position[0].info & (CCI_LAG | CCI_RETIRED):
                return False
            if not (
                player
                and position
                and ctx._state_at is not None
                and len(ctx.players) == ctx._reported_players
            ):
                continue
            if (
                not ctx.viewing_local_driver
                or not ctx._mci_cars_by_plid.keys() <= ctx.players.keys()
                or any(
                    other.player_id != plid and not other.player_type & (PTYPE_AI | PTYPE_REMOTE)
                    for other in ctx.players.values()
                )
            ):
                return False
            if not verifying:
                verifying = True
                writer.write(build_tiny_packet(TINY_SST, req_i=probe))
                writer.write(build_tiny_packet(TINY_RIP, req_i=probe))
            elif state_ok and live_ok:
                return time.monotonic() - position[1] <= _MCI_STALE_S

    @property
    def failure(self) -> BaseException | None:
        """The error that ended the client for good, or ``None``.

        ``None`` while the client is running, reconnecting included, and
        after an orderly :meth:`stop`.
        """
        task = self._task
        if task is None or not task.done() or task.cancelled():
            return None
        return task.exception()

    async def wait_closed(self) -> None:
        """Return when the client has stopped serving; raise what stopped it.

        A lost connection does not stop the client (it reconnects). This
        returns only after :meth:`stop`, or when the connection dropped and
        ``reconnect`` is false, and raises :class:`InSimVersionError` when a
        reconnection found an LFS that speaks another InSim version.
        """
        task = self._task
        if task is None:
            return
        await asyncio.wait({task})
        failure = None if task.cancelled() else task.exception()
        if failure is not None:
            raise failure

    def _isi_packet(self) -> bytes:
        if not 0 < int(self.port) <= 0xFFFF:
            raise ValueError(f"InSim port must be between 1 and 65535, got {self.port!r}")
        flags = ISF_LOCAL
        if self.request_hlv:
            flags |= ISF_HLV
        if self.request_obh:
            flags |= ISF_OBH
        if self.request_con:
            flags |= ISF_CON
        if self.request_mci:
            flags |= ISF_MCI
        # No Prefix: on a host it would hide every chat message that starts
        # with that character from all players, and we never read IS_MSO.
        return build_isi_packet(
            udp_port=0,
            flags=flags,
            interval_ms=self.mci_interval_ms if self.request_mci else 0,
            admin_password=self.admin_password,
            iname=self.client_name,
            # "ReqI: If non-zero LFS will send an IS_VER packet".
            req_i=_REQ_I,
        )

    async def _connect(self) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        """Open the InSim TCP socket, waiting for LFS if asked to.

        With ``connect_retry_interval_s == 0`` (default) this is a single
        attempt. With a positive interval the call retries for as long as it
        takes, so the capture process can be started before LFS is open or
        before ``/insim`` is enabled; an error that waiting cannot fix is
        raised at once all the same.
        """
        attempts = 0
        while True:
            try:
                return await self._open_connection()
            except InSimConnectError as exc:
                if self.connect_retry_interval_s <= 0 or not exc.retryable:
                    raise
                attempts += 1
                if attempts == 1 or attempts % 10 == 0:
                    # The Studio's capture tab recognises this line.
                    _LOG.warning(
                        "[insim] waiting for LFS on %s:%d (%s; attempt %d)",
                        self.host,
                        self.port,
                        type(exc.__cause__ or exc).__name__,
                        attempts,
                    )
                await asyncio.sleep(self.connect_retry_interval_s)

    async def _open_connection(self) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        """One connection attempt, bounded by ``connect_timeout_s``."""
        where = f"{self.host}:{self.port}"
        timeout = self.connect_timeout_s if self.connect_timeout_s > 0 else None
        try:
            async with asyncio.timeout(timeout):
                return await asyncio.open_connection(self.host, self.port)
        except (socket.gaierror, UnicodeError) as exc:
            # A name that does not resolve will not start resolving because
            # we ask again: most likely a typing mistake in the host.
            raise InSimConnectError(
                f"cannot resolve the InSim host {self.host!r}: {exc}", retryable=False
            ) from exc
        except TimeoutError as exc:
            raise InSimConnectError(
                f"no answer from {where} within {self.connect_timeout_s:g} s"
            ) from exc
        except OSError as exc:
            raise InSimConnectError(
                f"cannot connect to InSim at {where}: {type(exc).__name__}: {exc}"
            ) from exc

    async def _handshake(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        isi: bytes,
    ) -> InSimVersion:
        """Send IS_ISI and wait for the IS_VER it asks for.

        InSim.txt: "It is advisable to request version information as soon
        as you have connected, to avoid problems when connecting to a host
        with a later or earlier version. You will be sent a version packet
        on connection if you set ReqI in the IS_ISI packet."
        """
        try:
            return await self._exchange_versions(reader, writer, isi)
        except BaseException:
            # Whatever went wrong, this connection is of no use.
            await _close_writer(writer)
            raise

    async def _exchange_versions(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        isi: bytes,
    ) -> InSimVersion:
        where = f"{self.host}:{self.port}"
        received_reply = False
        try:
            writer.write(isi)
            await writer.drain()
            async with asyncio.timeout(self.handshake_timeout_s):
                while True:
                    header = await reader.readexactly(1)
                    received_reply = True  # even a truncated packet counts as a reply
                    packet = await _read_packet_body(reader, header)
                    if packet[1] == ISP_VER:
                        version = InSimVersion.parse(packet)
                        break
                    self._dispatch(packet)
        except TimeoutError:
            raise InSimHandshakeError(
                f"{where} accepted the connection but did not answer IS_ISI with IS_VER "
                f"within {self.handshake_timeout_s:g} s: is that the InSim port of LFS?"
            ) from None
        except (asyncio.IncompleteReadError, OSError) as exc:
            error = InSimHandshakeError(
                f"LFS at {where} closed the connection during the InSim handshake "
                "(wrong admin password, or every InSim slot in use?)"
            )
            error.closed_before_reply = not received_reply and isinstance(
                exc, (asyncio.IncompleteReadError, ConnectionError)
            )
            raise error from exc
        except InSimProtocolError as exc:
            raise InSimHandshakeError(f"{where} does not speak InSim: {exc}") from exc
        except (struct.error, IndexError) as exc:
            raise InSimHandshakeError(f"{where} sent a malformed IS_VER: {exc}") from exc
        if version.insim_ver != INSIM_VERSION:
            hint = (
                "LFS 0.8B or later is required"
                if version.insim_ver < INSIM_VERSION
                else "this LFS no longer speaks it; a newer LFS Race Engineer is required"
            )
            raise InSimVersionError(
                f"LFS {version.version} at {where} speaks InSim {version.insim_ver}, "
                f"this program speaks InSim {INSIM_VERSION} only: {hint}"
            )
        return version

    def _request_state(self, writer: asyncio.StreamWriter) -> None:
        """Ask LFS for the state it only reports when something changes.

        IS_STA (track, weather, race), IS_NCN for every connection, IS_NPL
        for every player and IS_RST (race rules, number of splits, finish
        and split nodes): without the last one those stay unknown until the
        next race start. TINY_SLC and TINY_MAL are skipped on purpose: they
        are only meaningful on a multiplayer host as admin, and LFS prints a
        red warning ("only for multiplayer hosts") otherwise.
        """
        for sub_t in (TINY_SST, TINY_NCN, TINY_NPL, TINY_RST):
            writer.write(build_tiny_packet(sub_t, req_i=_REQ_I))

    async def stop(self) -> None:
        """Stop serving and close the connection (LFS is told: TINY_CLOSE)."""
        if self._hud is not None:
            self.update_spectator_hud(False, time.monotonic())
            self._hud = None
        task = self._task
        if task is not None:
            # Cancel until it has ended: one cancellation is enough for the
            # code here, but it must not be possible for stop() to wait for
            # ever on a task that some await made deaf to the first one.
            while not task.done():
                task.cancel()
                await asyncio.wait({task}, timeout=1.0)
            if not task.cancelled():
                # Mark a fatal error as seen (asyncio complains about task
                # errors nobody looked at); ``failure`` still reports it.
                task.exception()
        writer, self._writer = self._writer, None
        if writer is not None:
            await _close_writer(writer, goodbye=True)
        self.context.connected = False

    # -- supervision --------------------------------------------------------

    async def _run(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        isi: bytes,
    ) -> None:
        """Serve the connection; when it ends, get a new one and carry on."""
        loop = asyncio.get_running_loop()
        delay = self.reconnect_initial_delay_s
        while True:
            connected_at = loop.time()
            reason = await self._serve(reader, writer)
            lasted_s = loop.time() - connected_at
            # Before anything else: consumers must stop trusting the context.
            self.context.mark_disconnected()
            self._hud = None
            self._hud_status = ""
            self._writer = None
            await _close_writer(writer)
            if lasted_s >= _STABLE_CONNECTION_S:
                delay = self.reconnect_initial_delay_s
            elif reason.startswith(_LFS_CLOSED) and lasted_s < 2.0:
                # LFS took IS_ISI, answered and hung up: it does not want us.
                reason += " right after the handshake: wrong admin password?"
            if not self.reconnect:
                _LOG.warning("[insim] connection to LFS lost after %.0f s (%s)", lasted_s, reason)
                return
            _LOG.warning(
                "[insim] connection to LFS lost after %.0f s (%s); reconnecting to %s:%d in %.2f s",
                lasted_s,
                reason,
                self.host,
                self.port,
                delay,
            )
            try:
                reader, writer, delay = await self._reconnect(isi, delay)
            except InSimError as exc:
                _LOG.error("[insim] giving up: %s", exc)
                raise

    async def _serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> str:
        """Read packets until the connection ends; say why it ended."""
        refresh = asyncio.get_running_loop().create_task(self._state_refresh_loop(writer))
        try:
            await self._read_loop(reader, writer)
        except asyncio.IncompleteReadError:
            return _LFS_CLOSED
        except ConnectionError as exc:
            # The same event seen from the other end: LFS hung up and we found
            # out by writing (EPIPE) or by a reset instead of by reading the
            # end of the stream. Which comes first depends on the platform
            # and on timing (Linux usually reports the write).
            return f"{_LFS_CLOSED} ({type(exc).__name__})"
        except TimeoutError as exc:
            if str(exc):  # the network stack gave up (ETIMEDOUT), not our watchdog
                return f"{type(exc).__name__}: {exc}"
            return f"nothing received for {SILENCE_TIMEOUT_S:g} s"
        except InSimProtocolError as exc:
            return str(exc)
        except OSError as exc:
            return f"{type(exc).__name__}: {exc}"
        finally:
            refresh.cancel()
            # Not ``await refresh`` under a suppress: that would also swallow
            # a cancellation of this task arriving while it waits, and stop()
            # would then wait for a supervisor that carries on reconnecting.
            await asyncio.wait({refresh})
        raise AssertionError("the read loop only ends by raising")

    def _next_delay(self, delay: float) -> float:
        return min(max(delay, 0.01) * 2, self.reconnect_max_delay_s)

    async def _reconnect(
        self, isi: bytes, delay: float
    ) -> tuple[asyncio.StreamReader, asyncio.StreamWriter, float]:
        """Connect and shake hands again, however long it takes.

        Waits ``delay`` before the first attempt and twice as long after
        every failure, up to ``reconnect_max_delay_s``. Everything is
        retried (LFS not running, InSim not enabled yet, a handshake cut
        short while LFS starts or stops) except an LFS that speaks another
        InSim version, which no retry can change. Returns the connection
        and the delay to use if it, too, is lost before it proved stable.
        """
        attempt = 0
        while True:
            await asyncio.sleep(delay)
            attempt += 1
            try:
                reader, writer = await self._open_connection()
                version = await self._handshake(reader, writer, isi)
            except InSimVersionError:
                raise
            except (InSimError, OSError) as exc:
                delay = self._next_delay(delay)
                _LOG.warning(
                    "[insim] reconnect attempt %d to %s:%d failed (%s); next attempt in %.2f s",
                    attempt,
                    self.host,
                    self.port,
                    exc,
                    delay,
                )
                continue
            # The LFS that answers may be a new process, on another track, in
            # another session: forget everything the old connection told us.
            self.context.reset_session()
            self._connected(version, writer)
            _LOG.warning(
                "[insim] reconnected to LFS %s at %s:%d after %d attempt(s); session state reset",
                version.version,
                self.host,
                self.port,
                attempt,
            )
            return reader, writer, self._next_delay(delay)

    # -- consumption --------------------------------------------------------

    async def events(self) -> AsyncIterator[object]:
        """Yield parsed InSim packets as they arrive.

        Events are buffered from the first call on: a client nobody listens
        to keeps none. If the consumer falls more than 2048 events behind,
        the oldest are dropped. Most users want :attr:`context` instead.

        The iteration ends when the client has stopped for good: after
        :meth:`stop`, or when the connection dropped with ``reconnect``
        false; it raises the error instead when the client had to give up
        (see :attr:`failure`). A lost connection that is being re-established
        only pauses it.
        """
        if self._queue is None:
            self._queue = asyncio.Queue(_EVENT_QUEUE_MAX)
        queue = self._queue
        while True:
            if queue.empty() and self._task is not None and self._task.done():
                break
            event = await queue.get()
            if event is _EVENTS_END:
                queue.put_nowait(_EVENTS_END)  # for any other listener
                break
            yield event
        failure = self.failure
        if failure is not None:
            raise failure

    def _end_events(self, _task: asyncio.Task[None]) -> None:
        """The supervisor ended: wake whoever waits in events()."""
        queue = self._queue
        if queue is not None:
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(_EVENTS_END)

    # -- internals ----------------------------------------------------------

    def _dispatch(self, packet: bytes) -> None:
        """Parse one packet and fold it into the context.

        A single malformed or unexpected packet must never end the read
        loop: if it did, every InSim-driven feature (radar, standings,
        gaps, view PLID) would freeze. Failures are logged and skipped.
        """
        ptype = packet[1]
        parser = _PACKET_PARSERS.get(ptype)
        if parser is None:
            if _LOG.isEnabledFor(logging.DEBUG):
                _LOG.debug("InSim RX type=%d size=%d not handled", ptype, len(packet))
            return
        try:
            event = parser(packet)
            if (self._spectator_mode is not None or self._camera_key) and isinstance(
                event, (InSimState, InSimRaceStart)
            ):
                self._spectator_track(event)
            self.context.update(event)
            if self._shot is not None and isinstance(event, InSimMCI):
                # The place of the eye rides on the report it was worked out from.
                for car in event.cars:
                    self._hold_shot(car)
            if self._hud and self._hud.overridden(event):
                if (
                    self._playback
                    and self._playback.sent
                    and isinstance(event, InSimInterfaceMode)
                    and event.sub_mode == NRM_NORMAL
                ):
                    # LFS clears /status during IS_RIP, even for pause. Wait
                    # for the confirmed game state before selecting a panel
                    # again. A different panel or Shift+F still wins.
                    self._hud.panel = NRM_NORMAL
                    self._hud.playback_reset = True
                else:
                    self._hud_overridden = self._hud.mode
                    self._hud = None
                self._hud_status = ""
            if isinstance(event, InSimReplayInfo) and self._spectator_mode is not None:
                if packet[2] == _REQ_I:
                    self._replay_status(event)
                elif packet[2] == _SKINS_REQ_I:
                    self._skin_reply(packet[2], packet[3], event)
            if self._skin_reload and isinstance(event, (InSimState, InSimReplayInfo)):
                self._skin_confirmation(packet[2], packet[3], event)
            if self._playback and isinstance(event, (InSimState, InSimReplayInfo)):
                self._playback_reply(packet[2], event)
        except Exception as exc:
            # Warn on the first failure of each packet type and then on
            # every hundredth, so one bad packet type cannot flood the log.
            count = self._parse_failures[ptype] = self._parse_failures.get(ptype, 0) + 1
            if count == 1 or count % 100 == 0:
                _LOG.warning(
                    "[insim] cannot handle packet type=%d size=%d (%s: %s; seen %d time(s))",
                    ptype,
                    len(packet),
                    type(exc).__name__,
                    exc,
                    count,
                )
            return
        # A trace for whoever asks for it (``capture --debug-insim``), never a
        # line of the log of Studio, which starts at INFO: ten and more a
        # second filled its files within the hour.
        if _LOG.isEnabledFor(logging.DEBUG):
            _LOG.debug(
                "InSim RX type=%d size=%d: view_plid=%s race_in_progress=%s lap_count=%s",
                ptype,
                len(packet),
                self.context.view_player_id,
                self.context.race_in_progress,
                dict(self.context.lap_count),
            )
        queue = self._queue
        if queue is not None:
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(event)

    async def _read_loop(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        while True:
            async with asyncio.timeout(SILENCE_TIMEOUT_S):
                packet = await read_packet(reader)
            if packet[1] == ISP_TINY and packet[3] == TINY_NONE:
                # "LFS will send a blank IS_TINY packet like this every 30
                # seconds ... You should reply with a blank IS_TINY packet".
                writer.write(build_tiny_packet(TINY_NONE))
            self._dispatch(packet)
            if packet[1] == ISP_TOC and packet[3] in self.context._unconfirmed_owners:
                # Both the capture and spectator clients need fresh PType
                # before they can trust the incoming driver's permissions.
                writer.write(build_tiny_packet(TINY_NPL, req_i=_REQ_I))

    async def _state_refresh_loop(self, writer: asyncio.StreamWriter) -> None:
        """Periodically re-request IS_STA so ``track`` stays in sync.

        Without this, a user who switches to a different track without
        restarting LFS (or if the spontaneous IS_STA from LFS was lost)
        keeps seeing the previous track in the live overlay forever.
        """
        try:
            while True:
                await asyncio.sleep(_STATE_REFRESH_INTERVAL_S)
                writer.write(build_tiny_packet(TINY_SST, req_i=_REQ_I))
                # Also re-request the player list so we recover from
                # any missed IS_NPL (e.g. user joined after the initial
                # handshake or rejoined after a /reset).
                writer.write(build_tiny_packet(TINY_NPL, req_i=_REQ_I))
                await writer.drain()
        except asyncio.CancelledError:
            raise
        except Exception:
            return
