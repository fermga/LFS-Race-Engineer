"""Live snapshot publisher for the Studio overlay.

Builds a small, JSON-serialisable dict that summarises the current race
state from a :class:`RaceContext` plus per-tick state (current lap time,
last sample). The capture CLI writes this to a ``live.json`` file every
~100 ms; the Studio Live tab tail-reads it to drive a helicorsa-style
radar and a Detect&Monitor-style gauge stack.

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
from .protocol.packets import CompCar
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


def _race_progress(
    ordered: list[CompCar],
    session_mode: str,
    node_to_s_m: list[float] | None,
    track_length_m: float,
) -> dict[int, float]:
    """Metres raced by each car: completed laps plus the position in the lap.

    A car one lap up is therefore ahead of a car on the lead lap wherever
    the two are on the track. ``node_to_s_m`` is indexed by the raw path
    node (``CompCar.node``) and holds the distance from the finish line,
    which is where the lap count changes. A car whose node is not in the
    table gets no progress (and no gap) rather than a made-up one. Empty
    outside a race and when there is no table.
    """
    progress: dict[int, float] = {}
    if session_mode != "race" or not node_to_s_m or track_length_m <= 0.0:
        return progress
    for c in ordered:
        s = node_distance_m(node_to_s_m, c.node)
        if s is not None:
            progress[c.player_id] = float(c.lap) * track_length_m + s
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
        entry["gap_to_leader_m"] = round(gap_m, 1)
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
        entry["interval_m"] = round(interval_m, 1)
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
) -> list[dict[str, Any]]:
    """One row per car in classification order, with gaps and pit facts.

    In a race the gaps are distances along the track (and seconds at the
    speed of the car in front); otherwise they are differences of best lap.
    Without a node table a race has positions but no gaps.
    """
    ordered = _order_cars(ctx, list(cars), session_mode)
    if not ordered:
        return []
    is_race = session_mode == "race"
    best_lap_for = _best_laps(ctx, ordered)
    pit_stop_count = _pit_stop_counts(ctx)
    in_pit = _cars_in_pit(ctx)
    progress_m = _race_progress(ordered, session_mode, node_to_s_m, track_length_m)
    race_gaps = _RaceGaps(ordered[0], progress_m, track_length_m)
    lap_gaps = _BestLapGaps(ordered[0], best_lap_for)

    out: list[dict[str, Any]] = []
    for c in ordered:
        plid = int(c.player_id)
        best = best_lap_for.get(c.player_id)
        entry: dict[str, Any] = {
            "pos": int(c.position),
            "plid": plid,
            "name": _player_name_for(ctx, plid),
            "lap": int(c.lap),
            "last_lap_ms": ctx.last_lap_ms.get(c.player_id),
            "best_lap_ms": int(best) if best is not None else None,
            "speed_kmh": round(float(c.speed_ms) * SPEED_MS_TO_KMH, 1),
            "rank_mode": session_mode,
            "view": (view_plid is not None and c.player_id == view_plid),
            "gap_to_leader_m": None,
            "gap_to_leader_s": None,
            "gap_to_leader_ms": None,
            "interval_m": None,
            "interval_s": None,
            "interval_ms": None,
            "laps_down": 0,
            "in_pit": bool(in_pit.get(plid, False)),
            "pit_stops": int(pit_stop_count.get(plid, 0)),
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
    node: int = 0
    lap: int = 0

    def to_dict(self) -> dict:
        return {
            "plid": self.plid,
            "x": round(self.x_local_m, 2),
            "y": round(self.y_local_m, 2),
            "d": round(self.distance_m, 2),
            "rel_v": round(self.relative_speed_ms, 2),
            "view": self.is_view,
            "node": int(self.node),
            "lap": int(self.lap),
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
                    node=int(c.node),
                    lap=int(c.lap),
                )
            )
            continue
        x_l, y_l = project_to_local(view, c)
        d = math.hypot(x_l, y_l)
        out.append(
            RadarCar(
                plid=c.player_id,
                x_local_m=x_l,
                y_local_m=y_l,
                distance_m=d,
                relative_speed_ms=c.speed_ms - view.speed_ms,
                is_view=False,
                node=int(c.node),
                lap=int(c.lap),
            )
        )
    return out


# Decimals kept for each per-sample value of the snapshot.
_TYRE_DECIMALS = {
    "temp_c": 1,
    "slip_frac": 3,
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
        except (TypeError, ValueError):
            continue
        tyres.append(tyre)
    return tyres


def _fill_view_laps(snap: dict[str, Any], ctx: RaceContext, plid: int) -> None:
    """Lap count, last and best lap and lap averages of the viewed car."""
    snap["view_plid"] = int(plid)
    lap_count = ctx.lap_count.get(plid)
    if lap_count is not None:
        snap["view_lap"] = int(lap_count)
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
    plid = view.player_id
    snap["view_position"] = int(view.position)
    snap["view_x_m"] = round(float(view.x_m), 2)
    snap["view_y_m"] = round(float(view.y_m), 2)
    snap["view_heading_rad"] = round(float(view.heading_rad), 4)
    snap["view_node"] = int(view.node)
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
    snap["cars_world"] = [
        {
            "plid": int(c.player_id),
            "x": round(float(c.x_m), 2),
            "y": round(float(c.y_m), 2),
            "pos": int(c.position),
            "node": int(c.node),
            "lap": int(c.lap),
            "view": c.player_id == plid,
        }
        for c in cars
    ]


def _fill_race_state(
    snap: dict[str, Any],
    ctx: RaceContext,
    *,
    node_to_s_m: list[float] | None,
    track_length_m: float,
) -> None:
    """Everything the snapshot takes from the InSim context."""
    snap["track"] = ctx.track
    snap["weather"] = ctx.weather
    snap["race_in_progress"] = ctx.race_in_progress
    snap["session_mode"] = _session_mode(ctx)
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
    last_sample_throttle: float | None = None,
    last_sample_brake: float | None = None,
    last_sample_clutch: float | None = None,
    last_sample_handbrake: float | None = None,
    last_sample_accel_lat_ms2: float | None = None,
    last_sample_accel_lon_ms2: float | None = None,
    last_sample_max_slip: float | None = None,
    last_sample_max_slip_ratio: float | None = None,
    last_sample_tyres: list[dict[str, Any]] | None = None,
    monotonic_ts: float = 0.0,
    delta_to_best_ms: int | None = None,
    predicted_lap_ms: int | None = None,
    spb_ms: int | None = None,
    fuel_laps_remaining: float | None = None,
    fuel_burn_pct_per_lap: float | None = None,
    ghost_node: int | None = None,
    last_sample_pit_limiter: bool | None = None,
    speed_delta_ms_vs_best: float | None = None,
    node_to_s_m: list[float] | None = None,
    track_length_m: float = 0.0,
    ended: bool = False,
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
        "view_plid": None,
        "view_position": None,
        "view_lap": None,
        "view_speed_ms": _rounded(last_sample_speed_ms, 3),
        "view_speed_kmh": _rounded(speed_kmh, 1),
        "view_rpm": _rounded(last_sample_rpm, 0),
        "view_gear": int(last_sample_gear) if last_sample_gear is not None else None,
        "view_fuel_pct": _rounded(last_sample_fuel_pct, 2),
        "view_throttle": _rounded(last_sample_throttle, 3),
        "view_brake": _rounded(last_sample_brake, 3),
        "view_clutch": _rounded(last_sample_clutch, 3),
        "view_handbrake": _rounded(last_sample_handbrake, 3),
        "view_accel_lat_ms2": _rounded(last_sample_accel_lat_ms2, 3),
        "view_accel_lon_ms2": _rounded(last_sample_accel_lon_ms2, 3),
        "view_max_slip": _rounded(last_sample_max_slip, 3),
        "view_max_slip_ratio": _rounded(last_sample_max_slip_ratio, 3),
        "tyres": _tyre_rows(last_sample_tyres),
        "view_x_m": None,
        "view_y_m": None,
        "view_heading_rad": None,
        "view_node": None,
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
        "fuel_burn_pct_per_lap": _rounded(fuel_burn_pct_per_lap, 3),
        "ghost_node": int(ghost_node) if ghost_node is not None else None,
        "view_pit_limiter": (
            bool(last_sample_pit_limiter) if last_sample_pit_limiter is not None else None
        ),
        "speed_delta_kmh_vs_best": _rounded(speed_delta_kmh, 2),
        "lap_averages_ms": {"stint": None, "clean": None, "total": None},
        "track": None,
        "weather": None,
        "race_in_progress": None,
        "session_mode": "practice",
        "traffic": None,
        "standings": [],
        "cars": [],
        "cars_world": [],
    }
    if ctx is None:
        return snap
    _fill_race_state(snap, ctx, node_to_s_m=node_to_s_m, track_length_m=track_length_m)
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
    "RadarCar",
    "build_radar_cars",
    "build_snapshot",
    "project_to_local",
    "write_snapshot_atomic",
]
