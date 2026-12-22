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
import logging
import socket
import struct
import time
from collections import deque
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from typing import Any

from ..constants import INSIM_DEFAULT_PORT
from .packets import (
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
    ISP_RST,
    ISP_SLC,
    ISP_SMALL,
    ISP_SPX,
    ISP_STA,
    ISP_TINY,
    ISP_TOC,
    ISP_VER,
    PTYPE_AI,
    PTYPE_REMOTE,
    TINY_CLOSE,
    TINY_CLR,
    TINY_MPE,
    TINY_NCN,
    TINY_NONE,
    TINY_NPL,
    TINY_REN,
    TINY_RST,
    TINY_SST,
    TINY_VTC,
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
    InSimResult,
    InSimSelectedCar,
    InSimSmall,
    InSimSplit,
    InSimState,
    InSimTakeOverCar,
    InSimTiny,
    InSimVersion,
    InSimVoteAction,
    build_isi_packet,
    build_tiny_packet,
    decode_pit_work,
)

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
# ReqI of every request we send. LFS echoes it in the answer, which is how
# an answer is told from a spontaneous packet of the same type; with ReqI 0
# LFS prints "InSim : TINY_xxx with no ReqI" on screen.
_REQ_I = 1
# Entries kept by each rolling event log of the context, and events buffered
# for a consumer of :meth:`InSimClient.events`. Both drop their oldest entry
# when full, so memory stays flat however long the session lasts.
_EVENT_LOG_MAX = 2048
_EVENT_QUEUE_MAX = 2048
# A car missing from IS_MCI for this long has left the track.
_MCI_STALE_S = 2.0
# With nothing received for this long the connection is taken for dead even
# though TCP has not said so (LFS on another machine that vanished from the
# network). It is the limit LFS applies to its own clients ("If InSim does
# not receive a packet for 70 seconds, it will close your connection"). A
# healthy LFS answers our state request every 5 s and sends a keep-alive
# every 30 s; a much shorter limit could take a long track load, during
# which LFS answers nothing, for a dead link and throw the session away.
_SILENCE_TIMEOUT_S = 70.0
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
    # From IS_STA: the ISS_* state flags (in game, replay, paused, free view
    # ...) and the camera selected in game (VIEW_*).
    state_flags: int | None = None
    in_game_cam: int | None = None
    # Session facts from IS_RST. The client asks for one at connect (TINY_RST),
    # so they are known without waiting for the next race start.
    host_flags: int | None = None  # HOSTF_* race rules
    timing: int | None = None  # raw Timing byte (see ``num_splits``)
    num_nodes: int | None = None  # nodes in the path
    finish_node: int | None = None  # node index of the finish line
    split_nodes: tuple[int, int, int] | None = None  # node index of each split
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
    # Per-PLID list of {split: split_time_ms} dicts, in order of completion.
    split_times_ms: dict[int, list[dict[int, int]]] = field(default_factory=dict)
    # Per-PLID splits of the lap in progress (see ``current_lap_splits``).
    _pending_splits: dict[int, dict[int, int]] = field(default_factory=dict)
    # Per-PLID fuel % at the end of each lap (IS_LAP Fuel200 / 2); an entry is
    # None when the host hides fuel ("/showfuel no").
    lap_fuel_pct: dict[int, list[float | None]] = field(default_factory=dict)
    # Last MCI snapshot (multi-car traffic).
    last_mci: InSimMCI | None = None
    # Per-PLID merged cache of the latest CompCar seen across IS_MCI
    # packets, with the monotonic timestamp of the last refresh. LFS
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
    # Per-PLID confirmed race result (IS_RES).
    results: dict[int, InSimResult] = field(default_factory=dict)
    # Current penalty per PLID (``penalty_events`` is the audit trail).
    penalties: dict[int, int] = field(default_factory=dict)
    # Per-PLID active flags: {FLG_BLUE / FLG_YELLOW: PLID of the obstructed car}.
    flag_state: dict[int, dict[int, int]] = field(default_factory=dict)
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

    # -- connection state -----------------------------------------------------

    def mark_disconnected(self) -> None:
        """The connection to LFS is gone: nothing here is refreshed any more.

        The cars last reported by IS_MCI are dropped at once, because a
        frozen traffic snapshot shows as ghost cars on the radar. The rest
        (laps, players, track) stays readable as the last known state until
        a new connection replaces it.
        """
        self.connected = False
        self._mci_cars_by_plid.clear()
        self.last_mci = None

    def reset_session(self) -> None:
        """Start again from nothing, as the same object.

        Called when a new connection replaces a lost one: LFS may have been
        restarted, be on another track or in another session, so nothing of
        the old state can be assumed. Consumers keep their reference to the
        context and see ``session_generation`` change.
        """
        generation = self.session_generation
        fresh = RaceContext()
        for spec in dataclasses.fields(self):
            setattr(self, spec.name, getattr(fresh, spec.name))
        self.session_generation = generation + 1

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
        self.race_in_progress = packet.race_in_progress
        self.qual_minutes = packet.qual_minutes
        self.race_laps = packet.race_laps
        self.track = packet.track
        self.weather = packet.weather
        self.wind = packet.wind
        self.state_flags = packet.flags
        self.in_game_cam = packet.in_game_cam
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
        self.host_flags = packet.flags
        self.timing = packet.timing
        self.num_nodes = packet.num_nodes
        self.finish_node = packet.finish_node
        self.split_nodes = (packet.split1_node, packet.split2_node, packet.split3_node)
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
        self.last_lap_ms.clear()
        self.last_split_ms.clear()
        self.lap_count.clear()
        self.race_laps_done.clear()
        self.lap_times_ms.clear()
        self.split_times_ms.clear()
        self._pending_splits.clear()
        self.lap_fuel_pct.clear()
        self.last_hlv.clear()
        self.hlv_events.clear()
        self.obh_events.clear()
        self.pit_stops.clear()
        self._pending_pits.clear()
        self.car_contacts.clear()
        self.finishes.clear()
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

    def _on_new_player(self, packet: InSimNewPlayer) -> None:
        if packet.num_in_race == 0:
            # "NumP: number in race - ZERO if this is a join request": a guest
            # asking to join (sent only with ISF_REQ_JOIN), not a player.
            return
        plid = packet.player_id
        if plid not in self.players:
            # A PLID we do not hold is a driver new to the race, and LFS hands
            # a freed PLID to the next one who joins: whatever is still filed
            # under this number belongs to somebody who left.
            self._forget_player_history(plid)
        if packet.req_i == 0:
            # A spontaneous IS_NPL for a known player: "if PLID already
            # exists, then leaving pits". An answer to our TINY_NPL (ReqI set)
            # only lists the player and says nothing about the garage.
            self.tele_pits.discard(plid)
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
        if not self.view_player_id and not packet.player_type & (PTYPE_AI | PTYPE_REMOTE):
            self.view_player_id = plid

    def _forget_player_history(self, plid: int) -> None:
        """Drop everything recorded under ``plid`` for a previous owner.

        ``finishes`` and ``results`` stay: they are the outcome of the race,
        a driver who finished and left keeps it, and each entry names its
        driver. They are emptied by the next race start.
        """
        for table in (
            self.last_lap_ms,
            self.last_split_ms,
            self.last_hlv,
            self.lap_count,
            self.race_laps_done,
            self.lap_times_ms,
            self.split_times_ms,
            self._pending_splits,
            self.lap_fuel_pct,
            self._pending_pits,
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
        self.tele_pits.add(plid)
        # A jump to the garage can bypass the pit exit and interrupt a stop.
        self.pit_lane.pop(plid, None)
        self._pending_pits.pop(plid, None)
        self._drop_from_traffic(plid)

    def _on_player_leaves(self, packet: InSimPlayerLeaves) -> None:
        # IS_PLL frees the slot: the player is gone, and so is every piece of
        # live state. The laps and events stay until the PLID is given to
        # somebody else, so they can still be read after the driver has left.
        plid = packet.player_id
        self.players.pop(plid, None)
        self.player_flags.pop(plid, None)
        self.tele_pits.discard(plid)
        self.camera.pop(plid, None)
        self.pit_lane.pop(plid, None)
        self.penalties.pop(plid, None)
        self.flag_state.pop(plid, None)
        self._pending_pits.pop(plid, None)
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
        self.tele_pits.clear()
        self.pit_lane.clear()
        self.penalties.clear()
        self.flag_state.clear()
        self._pending_pits.clear()
        self._pending_splits.clear()
        self._mci_cars_by_plid.clear()
        self.last_mci = None

    def _clear_players(self) -> None:
        """Nobody is in the race any more (TINY_CLR, TINY_MPE)."""
        self._clear_track()
        self.players.clear()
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
        elif sub_t == TINY_VTC:
            # "When a vote is cancelled, LFS sends this IS_TINY".
            self.last_vote_action = None

    def _on_lap(self, packet: InSimLap) -> None:
        plid = packet.player_id
        self.last_lap_ms[plid] = packet.lap_time_ms
        self.lap_count[plid] = self.lap_count.get(plid, 0) + 1
        self.race_laps_done[plid] = packet.laps_done
        self.lap_times_ms.setdefault(plid, []).append(packet.lap_time_ms)
        self.lap_fuel_pct.setdefault(plid, []).append(packet.fuel_pct)
        pending = self._pending_splits.pop(plid, {})
        self.split_times_ms.setdefault(plid, []).append(pending)

    def _on_split(self, packet: InSimSplit) -> None:
        plid = packet.player_id
        self.last_split_ms.setdefault(plid, {})[packet.split] = packet.split_time_ms
        self._pending_splits.setdefault(plid, {})[packet.split] = packet.split_time_ms

    def _on_hot_lap_valid(self, packet: InSimHotLapValid) -> None:
        self.last_hlv[packet.player_id] = packet
        self.hlv_events.append(packet)

    def _on_object_hit(self, packet: InSimObjectHit) -> None:
        self.obh_events.append(packet)

    def _on_pit(self, packet: InSimPit) -> None:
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
        self._pending_pits[packet.player_id] = rec
        self.pit_stops.append(rec)

    def _on_pit_stop_finish(self, packet: InSimPitStopFinish) -> None:
        rec = self._pending_pits.pop(packet.player_id, None)
        if rec is not None:
            rec.stop_time_ms = packet.stop_time_ms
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
        for car in packet.cars:
            plid = int(car.player_id)
            # A late position cannot bring a car back from the garage.
            if plid not in self.tele_pits:
                self._mci_cars_by_plid[plid] = (car, now_t)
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

    def _on_new_connection(self, packet: InSimNewConnection) -> None:
        self.connections[packet.connection_id] = packet

    def _on_connection_left(self, packet: InSimConnectionLeft) -> None:
        self.connections.pop(packet.connection_id, None)
        self.selected_cars.pop(packet.connection_id, None)
        self.interface_mode.pop(packet.connection_id, None)

    def _on_rename(self, packet: InSimConnPlayerRename) -> None:
        connection = self.connections.get(packet.connection_id)
        if connection is not None:
            connection.player_name = packet.player_name
        # The connection's own car carries its name; its AI drivers do not.
        for player in self.players.values():
            if player.connection_id == packet.connection_id and not player.player_type & PTYPE_AI:
                player.player_name = packet.player_name
                player.plate = packet.plate

    def _on_selected_car(self, packet: InSimSelectedCar) -> None:
        self.selected_cars[packet.connection_id] = packet.car_name

    def _on_mods_allowed(self, packet: InSimModsAllowed) -> None:
        self.allowed_mods = packet.mod_ids

    def _on_pit_lane(self, packet: InSimPitLane) -> None:
        self.pit_lane[packet.player_id] = packet.fact

    def _on_vote_action(self, packet: InSimVoteAction) -> None:
        self.last_vote_action = packet.action

    def _on_car_contact(self, packet: InSimCarContact) -> None:
        self.car_contacts.append(packet)

    def _on_finish(self, packet: InSimFinish) -> None:
        self.finishes[packet.player_id] = packet

    def _on_result(self, packet: InSimResult) -> None:
        self.results[packet.player_id] = packet

    def _on_take_over(self, packet: InSimTakeOverCar) -> None:
        self.driver_swaps.append(packet)
        # The car now belongs to another connection: a later rename of the
        # old one must not touch it, and one of the new driver must.
        player = self.players.get(packet.player_id)
        if player is not None:
            player.connection_id = packet.new_connection_id
            driver = self.connections.get(packet.new_connection_id)
            if driver is not None:
                player.player_name = driver.player_name

    def _on_penalty(self, packet: InSimPenalty) -> None:
        self.penalties[packet.player_id] = packet.new_penalty
        self.penalty_events.append(packet)

    def _on_flag(self, packet: InSimFlag) -> None:
        self.flag_events.append(packet)
        slot = self.flag_state.setdefault(packet.player_id, {})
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


async def _read_packet(reader: asyncio.StreamReader) -> bytes:
    """Read one whole InSim packet.

    Raises ``asyncio.IncompleteReadError`` when LFS closes the connection
    and :class:`InSimProtocolError` when the stream is not InSim.
    """
    return await _read_packet_body(reader, await reader.readexactly(1))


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

        self.context = RaceContext()
        # The connection in use, if any, and the task that serves it and
        # replaces it when it drops.
        self._writer: asyncio.StreamWriter | None = None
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
        self._request_state(writer)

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
            return f"nothing received for {_SILENCE_TIMEOUT_S:g} s"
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
            self.context.update(event)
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
        if _LOG.isEnabledFor(logging.INFO):
            _LOG.info(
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
            async with asyncio.timeout(_SILENCE_TIMEOUT_S):
                packet = await _read_packet(reader)
            if packet[1] == ISP_TINY and packet[3] == TINY_NONE:
                # "LFS will send a blank IS_TINY packet like this every 30
                # seconds ... You should reply with a blank IS_TINY packet".
                writer.write(build_tiny_packet(TINY_NONE))
            self._dispatch(packet)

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
