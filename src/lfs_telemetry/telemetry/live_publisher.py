"""Live snapshot publisher for the Studio overlay.

Builds a small, JSON-serialisable dict that summarises the current race
state from a :class:`RaceContext` plus per-tick state (current lap time,
last sample). The capture CLI writes this to a ``live.json`` file every
~100 ms; the Studio Live tab tail-reads it to drive a helicorsa-style
radar and a Detect&Monitor-style gauge stack.

What is published
-----------------
Only what a view reads, plus the three keys that describe the capture
itself (``ts``, ``insim_connected``, ``capture_ended``; see
:func:`build_snapshot`). The readers' half of the contract is the table
in ``tests/studio/test_live_snapshot_contract.py``, which fails when a
key is published that nobody reads. The snapshot is rewritten ten times
a second and read as often: with a full grid, the keys nobody read
(world positions of every car, the same facts under two names) were
close to half of the file.

Design notes
------------
* The snapshot is built by pure functions (no I/O, no global state);
  :func:`write_snapshot_atomic` is the only one that touches the disk.
* Coordinate frame for the radar is "view car centred, view-heading
  rotated up": we transform every other car's world XY into the view
  car's local frame so the radar always points where the driver is
  looking, exactly like helicorsa / acRadar.
"""

from __future__ import annotations

import contextlib
import json
import logging
import math
import os
import tempfile
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .constants import SPEED_MS_TO_KMH
from .lap_averages import compute_lap_averages
from .protocol.insim import RaceContext
from .protocol.packets import CCI_BLUE, CCI_YELLOW, CompCar, race_laps_kind
from .track.loader import node_distance_m
from .traffic import _build_snapshot

_LOG = logging.getLogger(__name__)

# Sort key of a car that has no race position / no lap time yet: after the rest.
_NO_POSITION = 10_000
_NO_LAP_MS = 10**9
# Below this speed (m/s) a gap in metres is not turned into seconds.
_MIN_GAP_SPEED_MS = 0.5


def _player_name_for(ctx: RaceContext, plid: int) -> str:
    """Name of the player, as InSim gave it (already decoded to text)."""
    p = ctx.players.get(plid)
    if p is None:
        return f"PLID {plid}"
    return (p.player_name or "").strip() or f"PLID {plid}"


def _race_position(car: CompCar) -> int:
    return car.position if car.position > 0 else _NO_POSITION


def _order_cars(ctx: RaceContext, cars: Iterable[CompCar], session_mode: str) -> list[CompCar]:
    """The cars in classification order.

    A race is ordered by position. Practice and qualifying are ordered by
    best lap; a driver without one goes down, then the latest lap and the
    race position break ties.
    """
    if session_mode == "race":
        return sorted(cars, key=lambda c: (_race_position(c), c.player_id))

    def by_best_lap(c: CompCar) -> tuple[int, int, int, int]:
        laps = ctx.lap_times_ms.get(c.player_id, [])
        best = min(laps) if laps else _NO_LAP_MS
        last = int(ctx.last_lap_ms.get(c.player_id) or _NO_LAP_MS)
        return (best, last, _race_position(c), c.player_id)

    return sorted(cars, key=by_best_lap)


class FinishLineSeam:
    """Keeps a car on its lap between the origin of the ruler and the timing line.

    The distance raced by a car is ``lap * track length + s``, with ``s``
    the distance of its path node from the origin of the track ruler
    (the finish node). The two do not turn over at the same place: ``s``
    goes back to 0 at the finish node, while LFS counts the lap at the
    timing line, a few metres further on (7.3 m at Blackwood). In between,
    for one or two IS_MCI updates, a car has ``s = 0`` with the lap count
    of the lap it is finishing: a whole lap less than a moment before. In
    the standings it showed a lap down, and the car behind it no gap.

    One snapshot cannot tell such a car from one that started the lap a
    moment ago, so this remembers where each car was at the last update.
    A car seen at the end of the ruler and then at its start *without a
    new lap count* is in that stretch, and is credited the lap it is about
    to be given, until LFS counts it or the car leaves the stretch.

    Keep one instance for the life of a capture and pass it to
    :func:`build_snapshot`.
    """

    #: How far from the origin of the ruler, on either side, a car can be
    #: while its lap count is behind (metres). The timing line is within a
    #: few metres of the origin; IS_MCI can skip an update at 100 m/s.
    WINDOW_M = 100.0

    def __init__(self) -> None:
        self._last: dict[int, tuple[int, float]] = {}  # plid -> (lap, s) last seen
        self._pending: dict[int, int] = {}  # plid -> the lap count that is behind

    def credit_m(self, plid: int, lap: int, s_m: float, track_length_m: float) -> float:
        """Metres to add to the distance raced by car ``plid``, seen now at ``s_m``."""
        window = min(self.WINDOW_M, 0.25 * track_length_m)
        last = self._last.get(plid)
        self._last[plid] = (lap, s_m)
        pending = self._pending.get(plid)
        if pending is not None and (lap != pending or s_m > window):
            # LFS counted the lap, or the car is somewhere else by now.
            del self._pending[plid]
            pending = None
        if (
            pending is None
            and last is not None
            and last[0] == lap
            and last[1] > track_length_m - window
            and s_m < window
        ):
            self._pending[plid] = pending = lap
        return track_length_m if pending is not None else 0.0

    def keep_only(self, plids: Iterable[int]) -> None:
        """Forget the cars that are no longer on track."""
        present = set(plids)
        for table in (self._last, self._pending):
            for plid in [plid for plid in table if plid not in present]:
                del table[plid]


def _race_progress(
    ordered: list[CompCar],
    session_mode: str,
    node_to_s_m: list[float] | None,
    track_length_m: float,
    seam: FinishLineSeam | None = None,
) -> dict[int, float]:
    """Metres raced by each car: completed laps plus the position in the lap.

    A car one lap up is therefore ahead of a car on the lead lap wherever
    the two are on the track. ``node_to_s_m`` is indexed by the raw path
    node (``CompCar.node``) and holds the distance from the finish node,
    the origin of the track ruler. The lap count changes a few metres
    after it, at the timing line; ``seam`` covers the stretch in between
    (see :class:`FinishLineSeam`). A car whose node is not in the table
    gets no progress (and no gap) rather than a made-up one. Empty outside
    a race and when there is no table.
    """
    progress: dict[int, float] = {}
    if session_mode != "race" or not node_to_s_m or track_length_m <= 0.0:
        return progress
    for c in ordered:
        s = node_distance_m(node_to_s_m, c.node)
        if s is not None:
            credit = seam.credit_m(c.player_id, c.lap, s, track_length_m) if seam else 0.0
            progress[c.player_id] = float(c.lap) * track_length_m + s + credit
    if seam is not None:
        seam.keep_only(c.player_id for c in ordered)
    return progress


def _best_laps(ctx: RaceContext, ordered: list[CompCar]) -> dict[int, int | None]:
    best: dict[int, int | None] = {}
    for c in ordered:
        laps = ctx.lap_times_ms.get(c.player_id, [])
        best[c.player_id] = int(min(laps)) if laps else None
    return best


def _pit_stop_counts(ctx: RaceContext) -> dict[int, int]:
    """Pit stops recorded so far for each PLID (IS_PIT / IS_PSF)."""
    counts: dict[int, int] = {}
    for rec in ctx.pit_stops:
        counts[rec.player_id] = counts.get(rec.player_id, 0) + 1
    return counts


def _cars_in_pit(ctx: RaceContext) -> dict[int, bool]:
    """Whether each PLID is in the pit lane, from its latest PITLANE_* fact.

    ``PITLANE_EXIT`` (0) means the car has just left; anything else (ENTER,
    NO_PURPOSE, DT, SG) means it is in.
    """
    return {int(plid): int(fact) != 0 for plid, fact in ctx.pit_lane.items()}


class _RaceGaps:
    """Gap to the leader and to the car in front, in a race, by distance."""

    def __init__(
        self, leader: CompCar, progress_m: dict[int, float], track_length_m: float
    ) -> None:
        self.leader_plid = leader.player_id
        self.leader_progress = progress_m.get(leader.player_id)
        self.leader_speed_ms = float(leader.speed_ms)
        self.progress_m = progress_m
        self.track_length_m = track_length_m
        self.prev_progress: float | None = None
        self.prev_speed_ms = 0.0

    @property
    def usable(self) -> bool:
        return self.leader_progress is not None

    def apply(self, entry: dict[str, Any], c: CompCar) -> None:
        this_progress = self.progress_m.get(c.player_id)
        if this_progress is not None and c.player_id != self.leader_plid:
            self._gap_to_leader(entry, c, this_progress)
            if self.prev_progress is not None:
                self._interval(entry, c, this_progress)
        self.prev_progress = this_progress
        self.prev_speed_ms = float(c.speed_ms)

    def _gap_to_leader(self, entry: dict[str, Any], c: CompCar, this_progress: float) -> None:
        assert self.leader_progress is not None
        gap_m = max(0.0, self.leader_progress - this_progress)
        laps_down = int(gap_m // self.track_length_m) if self.track_length_m > 0.0 else 0
        entry["laps_down"] = laps_down
        speed = self.leader_speed_ms
        if speed <= _MIN_GAP_SPEED_MS:
            speed = float(c.speed_ms)
        if speed > _MIN_GAP_SPEED_MS and laps_down == 0:
            entry["gap_to_leader_s"] = round(gap_m / speed, 2)

    def _interval(self, entry: dict[str, Any], c: CompCar, this_progress: float) -> None:
        assert self.prev_progress is not None
        interval_m = max(0.0, self.prev_progress - this_progress)
        speed = self.prev_speed_ms
        if speed <= _MIN_GAP_SPEED_MS:
            speed = float(c.speed_ms)
        if speed > _MIN_GAP_SPEED_MS and interval_m < self.track_length_m:
            entry["interval_s"] = round(interval_m / speed, 2)


class _BestLapGaps:
    """Gap to the leader and to the car in front, by best lap time."""

    def __init__(self, leader: CompCar, best_lap_for: dict[int, int | None]) -> None:
        self.leader_plid = leader.player_id
        self.leader_best = best_lap_for.get(leader.player_id)
        self.prev_best: int | None = None

    def apply(self, entry: dict[str, Any], c: CompCar, best: int | None) -> None:
        if best is None:
            return
        if self.leader_best is not None and c.player_id != self.leader_plid:
            entry["gap_to_leader_ms"] = int(best - self.leader_best)
        if self.prev_best is not None:
            entry["interval_ms"] = int(best - self.prev_best)
        self.prev_best = best


def _build_standings(
    ctx: RaceContext,
    cars: Iterable[CompCar],
    *,
    view_plid: int | None,
    session_mode: str,
    node_to_s_m: list[float] | None = None,
    track_length_m: float = 0.0,
    seam: FinishLineSeam | None = None,
) -> list[dict[str, Any]]:
    """One row per car in classification order, with gaps and pit facts.

    In a race the gaps are distances along the track, published as seconds
    at the speed of the car in front (and as ``laps_down`` once a lap or
    more); otherwise they are differences of best lap. Without a node
    table a race has positions but no gaps.
    """
    ordered = _order_cars(ctx, list(cars), session_mode)
    if not ordered:
        return []
    is_race = session_mode == "race"
    best_lap_for = _best_laps(ctx, ordered)
    pit_stop_count = _pit_stop_counts(ctx)
    in_pit = _cars_in_pit(ctx)
    progress_m = _race_progress(ordered, session_mode, node_to_s_m, track_length_m, seam)
    race_gaps = _RaceGaps(ordered[0], progress_m, track_length_m)
    lap_gaps = _BestLapGaps(ordered[0], best_lap_for)

    out: list[dict[str, Any]] = []
    for c in ordered:
        plid = int(c.player_id)
        best = best_lap_for.get(c.player_id)
        entry: dict[str, Any] = {
            "pos": int(c.position),
            # Which car it is from one snapshot to the next (two cars can
            # share a name), and where it is on the track, for whoever
            # draws the race: the observer page.
            "plid": plid,
            "x": round(float(c.x_m), 1),
            "y": round(float(c.y_m), 1),
            "name": _player_name_for(ctx, plid),
            "lap": int(c.lap),
            "last_lap_ms": ctx.last_lap_ms.get(c.player_id),
            "best_lap_ms": int(best) if best is not None else None,
            "view": (view_plid is not None and c.player_id == view_plid),
            "gap_to_leader_s": None,
            "gap_to_leader_ms": None,
            "interval_s": None,
            "interval_ms": None,
            "laps_down": 0,
            "in_pit": bool(in_pit.get(plid, False)),
            "pit_stops": int(pit_stop_count.get(plid, 0)),
            # The flags LFS shows this car: blue, it is in the way of a car
            # that laps it; yellow, it is slow or stopped where it is a danger.
            "blue_flag": bool(c.info & CCI_BLUE),
            "yellow_flag": bool(c.info & CCI_YELLOW),
            # It has crossed the line at the end of the race (IS_FIN).
            "finished": plid in ctx.finishes,
        }
        if is_race:
            if race_gaps.usable:
                race_gaps.apply(entry, c)
        else:
            lap_gaps.apply(entry, c, best)
        out.append(entry)
    return out


def _session_mode(ctx: RaceContext) -> str:
    # LFS InSim convention:
    # race_in_progress: 0=none, 1=race, 2=qualifying.
    rip = int(ctx.race_in_progress or 0)
    if rip == 1:
        return "race"
    if rip == 2:
        return "qualifying"
    return "practice"


@dataclass(slots=True)
class RadarCar:
    """A single opponent on the radar in the view car's local frame.

    ``x_local`` is right-positive, ``y_local`` is forward-positive (so
    a car directly ahead has ``y_local > 0`` and ``x_local ≈ 0``).
    """

    plid: int
    x_local_m: float
    y_local_m: float
    distance_m: float
    relative_speed_ms: float
    is_view: bool
    #: Which way the car points against the view car: 0 the same way,
    #: positive turned to the left (anticlockwise seen from above).
    relative_heading_rad: float = 0.0

    def to_dict(self) -> dict:
        """What the snapshot carries of the car: where it is around the view car
        and which way it points (``h``, degrees, + to the left)."""
        return {
            "plid": self.plid,
            "x": round(self.x_local_m, 2),
            "y": round(self.y_local_m, 2),
            "d": round(self.distance_m, 2),
            "h": round(math.degrees(self.relative_heading_rad), 1),
            "view": self.is_view,
        }


def project_to_local(view: CompCar, other: CompCar) -> tuple[float, float]:
    """Re-exported from :mod:`lfs_telemetry.telemetry.heading`.

    Kept here for backward compatibility with callers (and tests) that
    import the symbol from ``live_publisher``. The canonical
    implementation lives in ``heading.py``; both this module and
    ``traffic.py`` import from there so a heading-convention change
    only needs to happen in one place.
    """
    from .heading import project_to_local as _impl

    return _impl(view, other)


def build_radar_cars(view: CompCar, cars: Iterable[CompCar]) -> list[RadarCar]:
    """Project every car (including ``view``) into the view-local frame."""
    out: list[RadarCar] = []
    for c in cars:
        if c is view or c.player_id == view.player_id:
            out.append(
                RadarCar(
                    plid=c.player_id,
                    x_local_m=0.0,
                    y_local_m=0.0,
                    distance_m=0.0,
                    relative_speed_ms=0.0,
                    is_view=True,
                )
            )
            continue
        x_l, y_l = project_to_local(view, c)
        d = math.hypot(x_l, y_l)
        turned = c.heading_rad - view.heading_rad
        out.append(
            RadarCar(
                plid=c.player_id,
                x_local_m=x_l,
                y_local_m=y_l,
                distance_m=d,
                relative_speed_ms=c.speed_ms - view.speed_ms,
                is_view=False,
                # Wrapped to half a turn either way.
                relative_heading_rad=math.atan2(math.sin(turned), math.cos(turned)),
            )
        )
    return out


# Decimals kept for each per-sample value of the snapshot.
_TYRE_DECIMALS = {
    "temp_c": 1,
    "slip_frac": 3,
    # The highest slip fraction since the snapshot before, and how far past
    # its limit the tyre went in that time (slip in peaks; 0: it did not).
    "slip_frac_peak": 3,
    "slip_excess": 2,
    "slip_ratio": 3,
    "load_n": 1,
    "tan_slip": 4,
    "fx_n": 1,
    "fy_n": 1,
}


def _rounded(value: Any, decimals: int) -> float | None:
    return round(float(value), decimals) if value is not None else None


def _tyre_rows(rows: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """The per-wheel rows, rounded; a row that cannot be read is left out."""
    tyres: list[dict[str, Any]] = []
    for row in rows or ():
        try:
            tyre: dict[str, Any] = {"corner": str(row.get("corner") or "?")}
            for key, decimals in _TYRE_DECIMALS.items():
                tyre[key] = _rounded(row.get(key), decimals)
            tyre["touching"] = bool(row.get("touching", False))
            # What the tyre did at any moment since the snapshot before
            # (see lfs_telemetry.telemetry.tyre_state).
            for event in ("lock", "spin", "slide"):
                tyre[event] = bool(row.get(event, False))
        except (TypeError, ValueError):
            continue
        tyres.append(tyre)
    return tyres


def _fill_view_laps(snap: dict[str, Any], ctx: RaceContext, plid: int) -> None:
    """Last and best lap and lap averages of the viewed car.

    The lap the car is on is not here: the views take it from the car's
    own row of ``standings`` (``CompCar.Lap``, the lap in progress), so
    that the header and the row below it cannot disagree.
    """
    last = ctx.last_lap_ms.get(plid)
    if last is not None:
        snap["last_lap_ms"] = int(last)
    laps = ctx.lap_times_ms.get(plid)
    if laps:
        # ``current_lap_ms - best_lap_ms`` is deliberately not published as
        # a delta: it is the time left to match the best lap if the line
        # were crossed now, which runs from about minus the lap time to 0
        # along the lap. The real delta comes from the caller
        # (``delta_to_best_ms``, computed by LapDeltaTracker).
        snap["best_lap_ms"] = int(min(laps))
        pit_in_laps = [p.laps_done for p in ctx.pit_stops if p.player_id == plid]
        snap["lap_averages_ms"] = compute_lap_averages(laps, pit_in_laps)


def _fill_view_car(
    snap: dict[str, Any],
    view: CompCar,
    cars: list[CompCar],
    *,
    node_to_s_m: list[float] | None,
    track_length_m: float,
) -> None:
    """Position of the viewed car, its neighbours on track and the radar."""
    snap["view_position"] = int(view.position)
    traffic = _build_snapshot(view, cars, node_to_s_m=node_to_s_m, track_length_m=track_length_m)
    snap["traffic"] = {
        "ahead_plid": traffic.car_ahead_plid,
        "ahead_pos": traffic.car_ahead_position,
        "ahead_gap_m": traffic.gap_to_ahead_m,
        "ahead_gap_s": traffic.gap_to_ahead_s,
        "behind_plid": traffic.car_behind_plid,
        "behind_pos": traffic.car_behind_position,
        "behind_gap_m": traffic.gap_to_behind_m,
        "behind_gap_s": traffic.gap_to_behind_s,
        "blue_flag": traffic.blue_flag_for_view,
        "yellow_flag": traffic.yellow_flag_active,
        "num_cars": traffic.num_cars,
    }
    snap["cars"] = [c.to_dict() for c in build_radar_cars(view, cars)]


def race_laps_total(ctx: RaceContext | None) -> int | None:
    """Laps of the race in progress (``None``: not a race over a number of laps)."""
    if ctx is None or ctx.race_laps is None or int(ctx.race_in_progress or 0) != 1:
        return None
    kind, total = race_laps_kind(ctx.race_laps)
    return total if kind == "laps" else None


def race_laps_to_go(ctx: RaceContext | None, plid: int | None) -> int | None:
    """Laps car ``plid`` still has to complete, the one in progress included.

    ``None`` when the session is not a race over a number of laps (practice,
    qualifying, a race by the hour), and once the car has done them all.
    """
    total = race_laps_total(ctx)
    if ctx is None or plid is None or total is None:
        return None
    left = total - int(ctx.lap_count.get(plid, 0))
    return left if left > 0 else None


def _fill_race_state(
    snap: dict[str, Any],
    ctx: RaceContext,
    *,
    node_to_s_m: list[float] | None,
    track_length_m: float,
    seam: FinishLineSeam | None,
) -> None:
    """Everything the snapshot takes from the InSim context."""
    snap["track"] = ctx.track
    snap["weather"] = ctx.weather
    snap["session_mode"] = _session_mode(ctx)
    snap["race_laps_total"] = race_laps_total(ctx)
    plid = ctx.view_player_id
    if plid is not None:
        _fill_view_laps(snap, ctx, plid)
    mci = ctx.last_mci
    if mci is None or not mci.cars:
        return
    snap["standings"] = _build_standings(
        ctx,
        mci.cars,
        view_plid=plid,
        session_mode=str(snap["session_mode"]),
        node_to_s_m=node_to_s_m,
        track_length_m=track_length_m,
        seam=seam,
    )
    view = next((c for c in mci.cars if c.player_id == plid), None) if plid is not None else None
    if view is not None:
        _fill_view_car(snap, view, mci.cars, node_to_s_m=node_to_s_m, track_length_m=track_length_m)


def build_snapshot(
    ctx: RaceContext | None,
    *,
    armed: bool,
    samples_count: int,
    current_lap_ms: int | None = None,
    last_sample_speed_ms: float | None = None,
    last_sample_rpm: float | None = None,
    last_sample_gear: int | None = None,
    last_sample_fuel_pct: float | None = None,
    last_sample_accel_lat_ms2: float | None = None,
    last_sample_accel_lon_ms2: float | None = None,
    last_sample_tyres: list[dict[str, Any]] | None = None,
    monotonic_ts: float = 0.0,
    delta_to_best_ms: int | None = None,
    predicted_lap_ms: int | None = None,
    spb_ms: int | None = None,
    fuel_laps_remaining: float | None = None,
    fuel_margin_laps: float | None = None,
    last_sample_pit_limiter: bool | None = None,
    speed_delta_ms_vs_best: float | None = None,
    node_to_s_m: list[float] | None = None,
    track_length_m: float = 0.0,
    ended: bool = False,
    seam: FinishLineSeam | None = None,
) -> dict[str, Any]:
    """Build a JSON-ready snapshot dict from the live race state.

    The ``last_sample_*`` values come from the newest telemetry sample; the
    rest from ``ctx``. Without a context (a capture without InSim) only the
    per-sample part is filled.

    Three keys are about the capture itself rather than the race:

    * ``ts`` is the clock of the capture process when the snapshot was
      built (``monotonic_ts``). It is the heartbeat of the file: it differs
      in every snapshot, so the file changes even when nothing else does.
      It cannot be compared with a clock of another process.
    * ``insim_connected`` says whether the capture has a connection to
      LFS's InSim *now*: ``False`` while it waits for LFS and after the
      connection is lost (the race state is then the last one seen, or
      none), ``None`` for a capture without InSim.
    * ``capture_ended`` is ``True`` only in the last snapshot of a capture
      (``ended``), which holds no values.

    ``seam`` is the capture's :class:`FinishLineSeam`: with it the
    standings of a race stay right while a car is between the origin of
    the ruler and the timing line. It is state kept from one snapshot to
    the next, so it must be the same object every time.
    """
    speed_kmh = (
        float(last_sample_speed_ms) * SPEED_MS_TO_KMH if last_sample_speed_ms is not None else None
    )
    speed_delta_kmh = (
        float(speed_delta_ms_vs_best) * SPEED_MS_TO_KMH
        if speed_delta_ms_vs_best is not None
        else None
    )
    snap: dict[str, Any] = {
        "ts": round(float(monotonic_ts), 3),
        "capture_ended": bool(ended),
        "insim_connected": bool(ctx.connected) if ctx is not None else None,
        "armed": bool(armed),
        "samples": int(samples_count),
        "view_position": None,
        "view_speed_kmh": _rounded(speed_kmh, 1),
        "view_rpm": _rounded(last_sample_rpm, 0),
        "view_gear": int(last_sample_gear) if last_sample_gear is not None else None,
        "view_fuel_pct": _rounded(last_sample_fuel_pct, 2),
        "view_accel_lat_ms2": _rounded(last_sample_accel_lat_ms2, 3),
        "view_accel_lon_ms2": _rounded(last_sample_accel_lon_ms2, 3),
        "tyres": _tyre_rows(last_sample_tyres),
        "current_lap_ms": int(current_lap_ms) if current_lap_ms else None,
        "last_lap_ms": None,
        "best_lap_ms": None,
        # The delta to the best lap, when the caller has one (from the track
        # ruler of OutSim, so also in a capture without InSim); the overlay
        # shows "--.---" otherwise.
        "delta_vs_best_ms": int(delta_to_best_ms) if delta_to_best_ms is not None else None,
        "predicted_lap_ms": int(predicted_lap_ms) if predicted_lap_ms is not None else None,
        "spb_ms": int(spb_ms) if spb_ms is not None else None,
        "fuel_laps_remaining": _rounded(fuel_laps_remaining, 2),
        # Laps of fuel over at the flag, in a race over a number of laps.
        "fuel_margin_laps": _rounded(fuel_margin_laps, 2),
        "view_pit_limiter": (
            bool(last_sample_pit_limiter) if last_sample_pit_limiter is not None else None
        ),
        "speed_delta_kmh_vs_best": _rounded(speed_delta_kmh, 2),
        "lap_averages_ms": {"stint": None, "clean": None, "total": None},
        "track": None,
        "weather": None,
        "session_mode": "practice",
        # Laps of the race in progress; ``None`` outside a race by laps.
        "race_laps_total": None,
        "traffic": None,
        "standings": [],
        "cars": [],
    }
    if ctx is None:
        return snap
    _fill_race_state(snap, ctx, node_to_s_m=node_to_s_m, track_length_m=track_length_m, seam=seam)
    return snap


def write_snapshot_atomic(path: Path, snap: dict[str, Any]) -> None:
    """Write ``snap`` as JSON to ``path`` atomically (write+os.replace).

    The Studio Live tab can read the file at any time without ever
    catching a half-written line.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(snap, fh, separators=(",", ":"))
        # On Windows ``os.replace`` can fail with PermissionError if a
        # reader (Studio overlay) holds the file open without
        # FILE_SHARE_DELETE.  Retry a couple of times before giving up;
        # the next ~100 ms tick will retry naturally anyway.
        last_exc: Exception | None = None
        for _ in range(3):
            try:
                os.replace(tmp_name, str(path))
                return
            except PermissionError as exc:
                last_exc = exc
        # Couldn't replace — clean tmp and surface as a debug log so
        # repeated failures (overlay holding the file open without
        # FILE_SHARE_DELETE, antivirus locking, etc.) become diagnosable
        # without flooding stderr. Missing one snapshot frame is not
        # fatal; the next ~100 ms tick retries naturally.
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        if last_exc is not None:
            _LOG.debug(
                "live snapshot atomic replace failed after retries: %s",
                last_exc,
            )
            return
    except Exception:
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise


__all__ = [
    "FinishLineSeam",
    "RadarCar",
    "build_radar_cars",
    "build_snapshot",
    "project_to_local",
    "write_snapshot_atomic",
]
