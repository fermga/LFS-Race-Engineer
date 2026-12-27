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
import itertools
import json
import logging
import math
import os
import tempfile
from collections.abc import Container, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .constants import SPEED_MS_TO_KMH, timed_ms
from .heading import motion_to_local, velocity
from .lap_averages import compute_lap_averages
from .live_gaps import PassageBook
from .protocol.insim import RaceContext
from .protocol.packets import (
    CCI_BLUE,
    CCI_OOB,
    CCI_RETIRED,
    CCI_YELLOW,
    PTYPE_AI,
    CompCar,
    race_laps_kind,
)
from .track.loader import node_distance_m
from .traffic import _build_snapshot

_LOG = logging.getLogger(__name__)

# Sort key of a car that has no race position / no lap time yet: after the rest.
_NO_POSITION = 10_000
_NO_LAP_MS = 10**9
# Below this speed (m/s) a gap in metres is not turned into seconds.
_MIN_GAP_SPEED_MS = 0.5
# How finely the pose of the observed car is given: to the centimetre and to
# less than a hundredth of a degree.
_POSE_DECIMALS = {"x": 2, "y": 2, "heading_rad": 4, "vx_ms": 2, "vy_ms": 2, "yaw_rate": 4}


def _display_runs(name: str, runs: tuple[tuple[int, str], ...]) -> list[list[Any]]:
    """Apply the same outer whitespace trim as the plain standings name."""
    parts: list[list[Any]] = []
    for colour, text in runs:
        if not parts:
            text = text.lstrip()
        if text:
            parts.append([colour, text])
    while parts:
        parts[-1][1] = parts[-1][1].rstrip()
        if parts[-1][1]:
            break
        parts.pop()
    if "".join(text for _, text in parts) != name or all(code == 8 for code, _ in parts):
        return []
    return parts


def _race_position(car: CompCar) -> int:
    return car.position if car.position > 0 else _NO_POSITION


def _best_lap_ms(laps: Iterable[int]) -> int | None:
    """An untimed crossing keeps its lap number but cannot set a record."""
    return min((ms for ms in laps if timed_ms(ms) is not None), default=None)


def _order_cars(
    ctx: RaceContext,
    cars: Iterable[CompCar],
    session_mode: str,
    best_lap_for: Mapping[int, int | None],
) -> list[CompCar]:
    """The cars in classification order.

    A race is ordered by position. Practice and qualifying are ordered by
    best lap; a driver without one goes down, then the latest lap and the
    race position break ties.
    """
    if session_mode == "race":
        return sorted(cars, key=lambda c: (_race_position(c), c.player_id))

    def by_best_lap(c: CompCar) -> tuple[int, int, int, int]:
        best = best_lap_for[c.player_id] or _NO_LAP_MS
        last = timed_ms(ctx.last_lap_ms.get(c.player_id)) or _NO_LAP_MS
        return (best, last, _race_position(c), c.player_id)

    return sorted(cars, key=by_best_lap)


class FinishLineSeam:
    """Keeps a car on its lap where the ruler and the lap count start again.

    The distance raced by a car is ``lap * track length + s``, with ``s``
    the distance of its path node from the origin of the track ruler
    (the finish node). The two do not turn over at once: ``s`` goes back to
    0 at the finish node, while LFS counts the lap a few metres after it
    (7.3 m at Blackwood) or before it (up to 24 m in a multiplayer replay at
    Rockingham). In between, for a few IS_MCI updates, a car is a whole lap
    behind or ahead of where it was a moment before. In the standings it
    showed a lap down, or no gap to the car in front.

    One snapshot cannot tell such a car from one that started the lap a
    moment ago, so this remembers how far each car had raced at the last
    update. Near the origin, a car that seems to have lost or gained a whole
    lap since then has not, and is credited the difference.

    Nor is the first time over the line after the start a lap: LFS says
    lap 1 from the grid on, so a car that has yet to get there has raced one
    less than its count.

    Keep one instance for the life of a capture and pass it to
    :func:`build_snapshot`.
    """

    #: How far from the origin of the ruler, on either side, the lap count
    #: of a car can be wrong (metres). LFS counts the lap within a few
    #: metres of the origin; IS_MCI can skip an update at 100 m/s.
    WINDOW_M = 100.0

    def __init__(self) -> None:
        self._raced_m: dict[int, float] = {}  # plid -> metres at the last update
        self._over_the_line: set[int] = set()  # plids that have been past it

    def credit_m(
        self, plid: int, lap: int, s_m: float, track_length_m: float, *, from_grid: bool = False
    ) -> float:
        """Metres to add to the distance raced by car ``plid``, seen now at ``s_m``.

        ``from_grid`` is a car seen on the grid when the race started.
        """
        window = min(self.WINDOW_M, 0.25 * track_length_m)
        raced, last = lap * track_length_m + s_m, self._raced_m.get(plid)
        credit = 0.0
        if s_m < window:
            credit = track_length_m  # past the origin, still to be counted
        elif s_m > track_length_m - window:
            credit = -track_length_m  # counted, still to get to the origin
        if last is None or abs(raced + credit - last) > 2.0 * window:
            credit = 0.0
        if lap > 1 or s_m < 0.5 * track_length_m:
            self._over_the_line.add(plid)
        elif from_grid and plid not in self._over_the_line:
            credit = -track_length_m
        self._raced_m[plid] = raced + credit
        return credit

    def keep_only(self, plids: Iterable[int]) -> None:
        """Forget the cars that are no longer on track."""
        present = set(plids)
        self._over_the_line &= present
        for plid in self._raced_m.keys() - present:
            del self._raced_m[plid]


def _race_progress(
    ordered: list[CompCar],
    session_mode: str,
    node_to_s_m: list[float] | None,
    track_length_m: float,
    seam: FinishLineSeam | None = None,
    grid: Container[int] = (),
) -> dict[int, float]:
    """Metres raced by each car: completed laps plus the position in the lap.

    A car one lap up is therefore ahead of a car on the lead lap wherever
    the two are on the track. ``node_to_s_m`` is indexed by the raw path
    node (``CompCar.node``) and holds the distance from the finish node,
    the origin of the track ruler. The lap count changes a few metres
    before or after it; ``seam`` covers the stretch in between and the
    cars of the starting ``grid`` that have yet to get to the line (see
    :class:`FinishLineSeam`). A car whose node is not in the table
    gets no progress (and no gap) rather than a made-up one. Empty outside
    a race and when there is no table.
    """
    progress: dict[int, float] = {}
    if session_mode != "race" or not node_to_s_m or track_length_m <= 0.0:
        return progress
    for c in ordered:
        s = node_distance_m(node_to_s_m, c.node)
        if s is not None:
            raced = float(c.lap) * track_length_m + s
            if seam is not None:
                raced += seam.credit_m(
                    c.player_id, c.lap, s, track_length_m, from_grid=c.player_id in grid
                )
            progress[c.player_id] = raced
    return progress


#: What a sector time of a car's last lap is (``standings[].sector_marks``).
SECTOR_PLAIN = 0
#: The best that car has done in the sector.
SECTOR_OWN_BEST = 1
#: The best anybody has done in it.
SECTOR_SESSION_BEST = 2


def lap_sectors(lap_ms: int, splits: Mapping[int, int], num_splits: int) -> list[int] | None:
    """Sector times (ms) of one lap of a track with ``num_splits`` split lines.

    A sector runs from the finish line to the first split, from a split to
    the next, and from the last split back to the line: one more than
    there are splits. ``splits`` are the times LFS gave at the splits of
    that lap, by number of split (1, 2, 3), each counted from the start of
    the lap. ``None`` for a lap that lacks a split, and for one whose
    times do not grow from a split to the next (a lap LFS did not time).
    """
    if timed_ms(lap_ms) is None:
        return None
    edges = [0]
    for number in range(1, num_splits + 1):
        split_ms = timed_ms(splits.get(number))
        if split_ms is None:
            return None
        edges.append(int(split_ms))
    edges.append(int(lap_ms))
    sectors = [after - before for before, after in itertools.pairwise(edges)]
    return sectors if all(sector > 0 for sector in sectors) else None


def _current_sectors(splits: Mapping[int, int], count: int) -> list[int]:
    """Completed sectors from S1 onwards. IS_SPX times are cumulative."""
    times: list[int] = []
    previous = 0
    for number in range(1, count + 1):
        elapsed = splits.get(number)
        if type(elapsed) is not int or timed_ms(elapsed) is None or elapsed <= previous:
            break
        times.append(elapsed - previous)
        previous = elapsed
    return times


def _sector_marks(times: list[int], own: list[int] | None, session: list[int]) -> list[int]:
    """A first reading or a tie counts as a best, with session best taking priority."""
    return [
        SECTOR_SESSION_BEST
        if ms <= session[i]
        else (SECTOR_OWN_BEST if own is None or ms <= own[i] else SECTOR_PLAIN)
        for i, ms in enumerate(times)
    ]


class SectorBook:
    """The sectors of each car's last lap, and which of them are a best.

    The context holds the split times of every lap completed. The book
    reads each lap once, when it is completed, and keeps the best time of
    every sector for each car; the best of the session is the best of
    those. (A snapshot is built ten times a second: going through every
    lap of every car each time would cost more with each lap raced.)

    A lap missing a split sets no sector records. It can still be the
    fastest real lap, in which case there are no reference sectors for
    that time. A track without a split line has only one sector, the lap
    itself, so the book has nothing for it.

    Keep one instance for the life of a capture and pass it to
    :func:`build_snapshot`. When the race is restarted, or a new player
    takes the number of one that left, the context starts the laps of
    those cars again, and so does the book.
    """

    def __init__(self) -> None:
        self._num_splits: int | None = None
        # plid -> the list of lap times read (the object of the context)
        # and how many of its laps were read.
        self._read: dict[int, tuple[list[int], int]] = {}
        self._best: dict[int, list[int]] = {}  # plid -> best time of each sector
        self._last: dict[int, list[int] | None] = {}  # plid -> sectors of the last lap
        # Fastest actual lap and the benchmark just before the last lap.
        self._fastest: dict[int, tuple[int, list[int] | None]] = {}
        self._previous_best: dict[int, list[int] | None] = {}
        self._session: list[int] | None = None  # best time of each sector, of them all

    @property
    def num_sectors(self) -> int | None:
        """Sectors a lap is timed in; ``None``: no split line, or LFS has not said."""
        return self._num_splits + 1 if self._num_splits else None

    def update(self, ctx: RaceContext) -> None:
        """Read the laps completed since the last time."""
        num_splits = ctx.num_splits
        if num_splits != self._num_splits:
            self._num_splits = num_splits
            self._read.clear()
            self._best.clear()
            self._last.clear()
            self._fastest.clear()
            self._previous_best.clear()
        if not num_splits:
            self._session = None
            return
        for plid in [plid for plid in self._read if plid not in ctx.lap_times_ms]:
            self._forget(plid)
        for plid, laps in ctx.lap_times_ms.items():
            read = self._read.get(plid)
            if read is None or read[0] is not laps or read[1] > len(laps):
                self._forget(plid)  # laps never read, or not the ones read before
                done = 0
            else:
                done = read[1]
            if done == len(laps):
                continue
            splits = ctx.split_times_ms.get(plid, [])
            sectors: list[int] | None = None
            for index in range(done, len(laps)):
                lap_splits = splits[index] if index < len(splits) else {}
                lap_ms = laps[index]
                sectors = lap_sectors(lap_ms, lap_splits, num_splits)
                record = self._fastest.get(plid)
                self._previous_best[plid] = record[1] if record is not None else None
                if timed_ms(lap_ms) is not None and (
                    record is None
                    or lap_ms < record[0]
                    or (lap_ms == record[0] and record[1] is None)
                ):
                    self._fastest[plid] = (lap_ms, sectors)
                if sectors is None:
                    continue
                best = self._best.get(plid)
                self._best[plid] = (
                    sectors
                    if best is None
                    else [min(pair) for pair in zip(best, sectors, strict=True)]
                )
            self._last[plid] = sectors
            self._read[plid] = (laps, len(laps))
        self._session = (
            [min(times) for times in zip(*self._best.values(), strict=True)] if self._best else None
        )

    def _forget(self, plid: int) -> None:
        self._read.pop(plid, None)
        self._best.pop(plid, None)
        self._last.pop(plid, None)
        self._fastest.pop(plid, None)
        self._previous_best.pop(plid, None)

    def best_lap_sectors_ms(self, plid: int, *, before_last: bool = False) -> list[int] | None:
        """Sectors from one fastest lap, optionally excluding the lap just completed."""
        if before_last:
            sectors = self._previous_best.get(plid)
        else:
            record = self._fastest.get(plid)
            sectors = record[1] if record is not None else None
        return list(sectors) if sectors is not None else None

    def sectors_ms(self, plid: int) -> list[int] | None:
        """Sector times of the last lap car ``plid`` completed, if it has them all."""
        last = self._last.get(plid)
        return list(last) if last is not None else None

    def marks(self, plid: int) -> list[int] | None:
        """What each of those times is: ``SECTOR_SESSION_BEST``, ``_OWN_BEST`` or ``_PLAIN``.

        A time that equals the best counts as the best: two cars with the
        same time in a sector both hold it.
        """
        last, best, session = self._last.get(plid), self._best.get(plid), self._session
        if last is None or best is None or session is None:
            return None
        return _sector_marks(last, best, session)

    def current_marks(self, times: Mapping[int, list[int]]) -> dict[int, list[int]]:
        """Compare every current split without adding unfinished laps to the records."""
        session = list(self._session or ())
        for sectors in times.values():
            for i, ms in enumerate(sectors):
                if i == len(session):
                    session.append(ms)
                elif ms < session[i]:
                    session[i] = ms
        return {
            plid: _sector_marks(sectors, self._best.get(plid), session)
            for plid, sectors in times.items()
        }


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
    """Gap to the leader and to the car in front, in a race."""

    def __init__(
        self,
        leader: CompCar,
        progress_m: dict[int, float],
        track_length_m: float,
        passages: PassageBook | None = None,
    ) -> None:
        self.leader = leader
        self.progress_m = progress_m
        self.track_length_m = track_length_m
        self.passages = passages
        self.prev: CompCar | None = None
        self.prev_gap: float | None = None

    def apply(self, entry: dict[str, Any], c: CompCar) -> None:
        gap: float | None = 0.0
        if c.player_id != self.leader.player_id:
            gap = interval = None
            interval_m = self._metres(self.prev, c)
            if self.prev is not None and interval_m is not None:
                interval = entry["interval_s"] = self._seconds(self.prev, c, interval_m)
            gap_m = self._metres(self.leader, c)
            if gap_m is not None:
                entry["laps_down"] = int(gap_m // self.track_length_m)
                gap = self._seconds(self.leader, c, gap_m)
                if gap is None and not entry["laps_down"]:
                    gap = self._added_up(interval)
                entry["gap_to_leader_s"] = gap
        self.prev, self.prev_gap = c, gap

    def _metres(self, front: CompCar | None, rear: CompCar) -> float | None:
        ahead = self.progress_m.get(front.player_id) if front is not None else None
        behind = self.progress_m.get(rear.player_id)
        return max(0.0, ahead - behind) if ahead is not None and behind is not None else None

    def _added_up(self, interval: float | None) -> float | None:
        """The gap to the leader from those in between, which are known much sooner.

        Not on the first lap: at a standing start the leader never drove
        the road between the other cars and its own place.
        """
        if self.leader.lap <= 1 or self.prev_gap is None or interval is None:
            return None
        return round(self.prev_gap + interval, 2)

    def _seconds(self, front: CompCar, rear: CompCar, gap_m: float) -> float | None:
        """``None`` for a whole lap or more, which is not told in seconds, and while unknown."""
        if gap_m >= self.track_length_m:
            return None
        speed = float(front.speed_ms if front.speed_ms > _MIN_GAP_SPEED_MS else rear.speed_ms)
        gap = gap_m / speed if speed > _MIN_GAP_SPEED_MS else None
        if self.passages is not None:
            gap = self.passages.gap_s(front, rear, gap_m, gap)
        return round(gap, 2) if gap is not None else None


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


def _checkpoint_gaps(ctx: RaceContext, rows: list[dict[str, Any]]) -> None:
    """Without a distance table use the last common race clock, in milliseconds."""
    by_place = {
        row["pos"]: row
        for row in rows
        if row["pos"] > 0 and row["node"] is not None and not row["in_pit"] and not row["finished"]
    }
    for pos, row in by_place.items():
        if pos == 1:
            continue
        for key, place in (("gap_to_leader_ms", 1), ("interval_ms", pos - 1)):
            other = by_place.get(place)
            if other is not None and other["lap"] == row["lap"]:
                row[key] = ctx.checkpoint_gap_ms(other["plid"], row["plid"], row["lap"])


def _build_standings(
    ctx: RaceContext,
    cars: Iterable[CompCar],
    *,
    view_plid: int | None,
    session_mode: str,
    live: bool,
    delayed: set[int],
    off_path: set[int],
    node_to_s_m: list[float] | None = None,
    track_length_m: float = 0.0,
    seam: FinishLineSeam | None = None,
    sector_book: SectorBook | None = None,
    passages: PassageBook | None = None,
) -> list[dict[str, Any]]:
    """One row per car in classification order, with gaps and pit facts.

    In a race the gaps are the seconds since the car in front was at the
    same place, from ``passages``, already brought up to date (and
    ``laps_down`` once a lap or more). Without it they are the distance
    along the track at the speed of the car in front. Without a node
    table, use the last common timing point.
    In timed sessions compare best laps. The sectors of each car's last
    lap come from ``sector_book``, already brought up to date.
    """
    grid = list(cars)
    if not grid:
        return []
    best_lap_for = {c.player_id: _best_lap_ms(ctx.lap_times_ms.get(c.player_id, ())) for c in grid}
    ordered = _order_cars(ctx, grid, session_mode, best_lap_for)
    is_race = session_mode == "race"
    pit_stop_count = _pit_stop_counts(ctx)
    in_pit = _cars_in_pit(ctx)
    # Keep every position in the order. Skipping a delayed row would pair
    # the cars on either side as if they were adjacent in the standings.
    on_path = [c for c in ordered if c.player_id not in off_path] if off_path else ordered
    progress_m = _race_progress(
        on_path, session_mode, node_to_s_m, track_length_m, seam, ctx.grid_positions
    )
    if seam is not None:
        seam.keep_only(c.player_id for c in ordered)  # off the path is still on track
    viewed_m = progress_m.get(view_plid) if view_plid is not None else None
    race_gaps = _RaceGaps(ordered[0], progress_m, track_length_m, passages)
    lap_gaps = _BestLapGaps(ordered[0], best_lap_for)

    pending: dict[int, list[int]] = {}
    out: list[dict[str, Any]] = []
    for c in ordered:
        plid = int(c.player_id)
        best = best_lap_for.get(c.player_id)
        player = ctx.players.get(plid)
        participant = ctx.race_entry(plid)
        # A connection's public PName can be known before its IS_NPL.
        driver = player or (
            ctx.connections.get(participant.waiting_for)
            if participant.waiting_for is not None
            else None
        )
        distance = progress_m.get(plid)
        # IS_MCI and IS_LAP can arrive in either order at the line. Until
        # both agree, neither sectors nor pace can be tied to the displayed lap.
        done = ctx.race_laps_done.get(plid) if is_race else None
        aligned = done is None or c.lap == done + 1
        book = sector_book if aligned else None
        current = plid not in delayed
        live_position = live and current
        finished = ctx.has_finished(plid)
        if live and current and not finished and book is not None and book.num_sectors:
            sectors = _current_sectors(ctx.current_lap_splits(plid), book.num_sectors - 1)
            if sectors:
                pending[plid] = sectors
        valid_position = plid not in off_path
        speed = c.speed_ms * SPEED_MS_TO_KMH
        vx, vy = velocity(c)
        entry: dict[str, Any] = {
            "entry_id": participant.entry_id,
            "pos": int(c.position),
            "grid_pos": ctx.grid_positions.get(plid) if is_race else None,
            # Keep official times independent of the live gap.
            "checkpoint": ctx.last_checkpoint(plid) if is_race and live_position else None,
            # Which car it is from one snapshot to the next (two cars can
            # share a name), and where it is on the track for both maps.
            "plid": plid,
            "is_ai": (
                bool(player.player_type & PTYPE_AI)
                if player is not None and participant.waiting_for is None
                else None
            ),
            # Signed whole laps relative to the viewed car. Integer truncation
            # keeps both sides of the finish line at zero for a close pair.
            "laps_vs_view": (
                int((distance - viewed_m) / track_length_m)
                if distance is not None and viewed_m is not None and track_length_m > 0
                else None
            ),
            "x": round(float(c.x_m), 2) if current else None,
            "y": round(float(c.y_m), 2) if current else None,
            # Absolute nose orientation, even at rest. The radar uses relative angles.
            "heading_rad": round(c.heading_rad, 4) if current else None,
            # How the three change in a second, for a view that is drawn
            # between two snapshots (see ``cars_age_s``).
            "vx": round(vx, 2) if current else None,
            "vy": round(vy, 2) if current else None,
            "w": round(c.ang_vel_rads, 3) if current else None,
            # Keep unreliable positions in the standings but out of track traffic.
            "node": int(c.node) if valid_position else None,
            # A fresh MCI speed needs no path node. This also covers a
            # pit lane or run-off area marked OOB. Keep gaps on path only.
            "speed_kmh": (
                round(speed, 1) if live_position and math.isfinite(speed) and speed >= 0 else None
            ),
            "name": (driver.player_name.strip() if driver else "") or f"PLID {plid}",
            "lap": int(c.lap),
            "last_lap_ms": timed_ms(ctx.last_lap_ms.get(c.player_id)),
            "pace_3_ms": ctx.three_lap_pace_ms(plid) if aligned else None,
            "recent_laps": None,
            "best_lap_ms": int(best) if best is not None else None,
            "view": (view_plid is not None and c.player_id == view_plid),
            "gap_to_leader_s": None,
            "gap_to_leader_ms": None,
            "interval_s": None,
            "interval_ms": None,
            "laps_down": 0,
            "in_pit": bool(in_pit.get(plid, False)),
            "pit_stops": int(pit_stop_count.get(plid, 0)),
            "penalty": ctx.penalties.get(plid, 0),
            # OOB invalidates progress along the circuit, not the position
            # itself. It is independent of reported collisions and pit work.
            "events": ctx.driver_events(plid) if live_position else {},
            "off_path": live_position and bool(c.info & CCI_OOB),
            "retired": live_position and bool(c.info & CCI_RETIRED),
            # The flags LFS shows this car: blue, it is in the way of a car
            # that laps it; yellow, it is slow or stopped where it is a danger.
            "blue_flag": current and bool(c.info & CCI_BLUE),
            "yellow_flag": current and bool(c.info & CCI_YELLOW),
            # It has crossed the line at the end of the race (IS_FIN).
            "finished": finished,
            # The sectors of its last lap (ms), and what each is: 2 the best
            # of the session, 1 the best of this car, 0 neither.
            "sectors_ms": book.sectors_ms(plid) if book is not None else None,
            "sector_marks": book.marks(plid) if book is not None else None,
            # The fastest completed lap is independent of which lap MCI
            # currently shows. A missing split leaves the reference empty.
            "best_lap_sectors_ms": (
                sector_book.best_lap_sectors_ms(plid) if sector_book is not None else None
            ),
            "current_sectors_ms": pending.get(plid),
            "current_sector_marks": None,
        }
        if driver and driver.name_runs and (runs := _display_runs(entry["name"], driver.name_runs)):
            entry["name_runs"] = runs
        if participant.handovers:
            handover: dict[str, Any] = {
                "count": participant.handovers,
                "previous": participant.previous,
                "lap": participant.lap,
            }
            if participant.previous and participant.previous_runs:
                runs = _display_runs(participant.previous, participant.previous_runs)
                if runs:
                    handover["previous_runs"] = runs
            entry["handover"] = handover
        if is_race:
            race_gaps.apply(entry, c)
        else:
            lap_gaps.apply(entry, c, best)
        out.append(entry)
    # Only the viewed car and those it races on both sides have to be compared.
    viewed = next((i for i, row in enumerate(out) if row["view"]), None)
    if viewed is not None:
        beside = 1 if is_race else 0
        for row in out[max(0, viewed - beside) : viewed + beside + 1]:
            row["recent_laps"] = [list(lap) for lap in ctx.recent_laps(row["plid"])]
    if is_race and live and (not node_to_s_m or track_length_m <= 0):
        _checkpoint_gaps(ctx, out)
    if pending and sector_book is not None:
        # A driver further down the order may already have set a faster split.
        marks = sector_book.current_marks(pending)
        for row in out:
            row["current_sector_marks"] = marks.get(row["plid"])
    return out


def _session_mode(ctx: RaceContext) -> str:
    rip = int(ctx.race_in_progress or 0)
    if rip == 1:
        # IS_STA also reports 1 for practice. Only an explicit zero lap
        # setting indicates practice, not an unknown or time-based limit.
        return "practice" if ctx.race_laps == 0 else "race"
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
    #: How the place and the heading above change in a second.
    vx_local_ms: float = 0.0
    vy_local_ms: float = 0.0
    relative_turn_rads: float = 0.0

    def to_dict(self) -> dict:
        """What the snapshot carries of the car: where it is around the view car
        and which way it points (``h``, degrees, + to the left), and how the
        three change in a second (``vx``, ``vy`` and ``w``)."""
        return {
            "plid": self.plid,
            "x": round(self.x_local_m, 2),
            "y": round(self.y_local_m, 2),
            "d": round(self.distance_m, 2),
            "h": round(math.degrees(self.relative_heading_rad), 1),
            "vx": round(self.vx_local_ms, 2),
            "vy": round(self.vy_local_ms, 2),
            "w": round(math.degrees(self.relative_turn_rads), 1),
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
        vx_l, vy_l = motion_to_local(view, c)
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
                vx_local_ms=vx_l,
                vy_local_ms=vy_l,
                relative_turn_rads=c.ang_vel_rads - view.ang_vel_rads,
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


def _pedal_fraction(value: float | None) -> float | None:
    """Reject an invalid reading before rounding it to a released or full pedal."""
    return round(value, 3) if value is not None and 0 <= value <= 1 else None


def _pose_row(pose: dict[str, float] | None) -> dict[str, float] | None:
    """Where the observed car is and how it moves; ``None`` unless all of it is known."""
    if pose is None or not all(math.isfinite(value) for value in pose.values()):
        return None
    return {key: round(float(pose[key]), decimals) for key, decimals in _POSE_DECIMALS.items()}


def car_values(
    *,
    live: bool,
    last_sample_speed_ms: float | None = None,
    last_sample_rpm: float | None = None,
    last_sample_gear: int | None = None,
    last_sample_throttle: float | None = None,
    last_sample_brake: float | None = None,
    last_sample_clutch: float | None = None,
    last_sample_steer_rad: float | None = None,
    last_sample_pose: dict[str, float] | None = None,
    last_sample_accel_lat_ms2: float | None = None,
    last_sample_accel_lon_ms2: float | None = None,
) -> dict[str, Any]:
    """What moves of the observed car, as the snapshot carries it.

    It is also what :class:`~.car_now.CarNow` tells between two snapshots.
    Whose the pedals and the place are is only sure while the capture is
    *live*: running, and connected to InSim if it uses it.
    """
    speed_kmh = (
        float(last_sample_speed_ms) * SPEED_MS_TO_KMH if last_sample_speed_ms is not None else None
    )
    return {
        "view_speed_kmh": _rounded(speed_kmh, 1),
        "view_rpm": _rounded(last_sample_rpm, 0),
        "view_gear": int(last_sample_gear) if last_sample_gear is not None else None,
        # The pedals, from 0 (released) to 1 (to the floor).
        "view_throttle": _pedal_fraction(last_sample_throttle) if live else None,
        "view_brake": _pedal_fraction(last_sample_brake) if live else None,
        "view_clutch": _pedal_fraction(last_sample_clutch) if live else None,
        # OutSim input_steer is the angle at the road wheels, positive left.
        "view_steer_deg": (
            round(math.degrees(last_sample_steer_rad), 1)
            if live and last_sample_steer_rad is not None and abs(last_sample_steer_rad) <= math.pi
            else None
        ),
        # From OutSim, in world axes: metres, radians and seconds. InSim says
        # ten times a second where every car is; this is as new as the sample,
        # for a view that is drawn between two snapshots.
        "view_pose": _pose_row(last_sample_pose) if live else None,
        "view_accel_lat_ms2": _rounded(last_sample_accel_lat_ms2, 3),
        "view_accel_lon_ms2": _rounded(last_sample_accel_lon_ms2, 3),
    }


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
    snap["last_lap_ms"] = timed_ms(ctx.last_lap_ms.get(plid))
    laps = ctx.lap_times_ms.get(plid)
    if laps:
        # ``current_lap_ms - best_lap_ms`` is deliberately not published as
        # a delta: it is the time left to match the best lap if the line
        # were crossed now, which runs from about minus the lap time to 0
        # along the lap. The real delta comes from the caller
        # (``delta_to_best_ms``, computed by LapDeltaTracker).
        snap["best_lap_ms"] = _best_lap_ms(laps)
        pit_in_laps = [p.laps_done for p in ctx.pit_stops if p.player_id == plid]
        # Keep the original lap numbers so pit visits still align.
        times = (timed_ms(ms) or 0 for ms in laps)
        snap["lap_averages_ms"] = compute_lap_averages(times, pit_in_laps)


def _fill_view_car(
    snap: dict[str, Any],
    view: CompCar,
    cars: list[CompCar],
    *,
    flags: set[int],
    delayed: set[int],
    node_to_s_m: list[float] | None,
    track_length_m: float,
    passages: PassageBook | None,
) -> None:
    """Position of the viewed car, its neighbours on track and the radar."""
    snap["view_position"] = int(view.position)
    traffic = _build_snapshot(
        view,
        cars,
        flags=flags,
        delayed=delayed,
        node_to_s_m=node_to_s_m,
        track_length_m=track_length_m,
        passages=passages,
    )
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
    current = (c for c in cars if c.player_id not in delayed)
    snap["cars"] = [c.to_dict() for c in build_radar_cars(view, current)]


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
    if ctx is None or plid is None or total is None or ctx.has_finished(plid):
        return None
    # A capture may have joined or reconnected part-way through the race.
    # IS_LAP gives the absolute count. Until the first crossing, IS_MCI
    # gives the lap in progress. Both include laps we did not witness.
    done = ctx.race_laps_done.get(plid)
    if done is None and ctx.last_mci is not None:
        car = next((c for c in ctx.last_mci.cars if c.player_id == plid), None)
        if car is not None and car.lap > 0:
            done = car.lap - 1
    left = total - (done if done is not None else ctx.lap_count.get(plid, 0))
    return left if left > 0 else None


def _split_nodes(ctx: RaceContext) -> list[int] | None:
    """Raw IS_RST nodes in checkpoint order for a standard timed track."""
    if not ctx.track or not ctx.track.strip() or ctx.timing is None or ctx.timing & 0xC0 != 0x40:
        return None
    count = ctx.num_splits
    raw = ctx.split_nodes
    if not count or raw is None or len(raw) < count:
        return None
    size, finish = ctx.num_nodes, ctx.finish_node
    if type(size) is not int or not 0 < size < 0xFFFF:
        return None
    if type(finish) is not int or not 0 <= finish < size:
        return None
    # Zero is a valid node. Never remove a missing checkpoint (0xffff)
    # and shift the following split into the wrong sector.
    nodes = list(raw[:count])
    if any(type(node) is not int or not 0 <= node < size for node in nodes):
        return None
    if finish in nodes or len(set(nodes)) != count:
        return None
    return nodes


def _fill_race_state(
    snap: dict[str, Any],
    ctx: RaceContext,
    *,
    node_to_s_m: list[float] | None,
    track_length_m: float,
    seam: FinishLineSeam | None,
    sector_book: SectorBook | None,
    passages: PassageBook | None,
) -> None:
    """Everything the snapshot takes from the InSim context."""
    snap["track"] = ctx.track
    snap["weather"] = ctx.weather
    snap["session_mode"] = _session_mode(ctx)
    snap["race_laps_total"] = race_laps_total(ctx)
    if sector_book is None:
        sector_book = SectorBook()  # nothing kept: every lap is read again
    sector_book.update(ctx)
    snap["num_sectors"] = sector_book.num_sectors
    snap["split_nodes"] = _split_nodes(ctx)
    plid = ctx.view_player_id
    if plid is not None:
        _fill_view_laps(snap, ctx, plid)
        if snap["session_mode"] in ("practice", "qualifying"):
            snap["view_previous_best_sectors_ms"] = sector_book.best_lap_sectors_ms(
                plid, before_last=True
            )
    mci = ctx.last_mci
    if mci is None or not mci.cars:
        return
    if (seen := ctx.cars_seen_at) is not None:
        snap["cars_age_s"] = round(max(0.0, snap["ts"] - seen), 3)
    delayed = ctx.delayed_car_ids(snap["ts"])
    off_path = delayed | {c.player_id for c in mci.cars if c.info & CCI_OOB}
    if passages is not None:
        passages.update(
            ctx,
            snap["ts"],
            node_to_s_m=node_to_s_m,
            track_length_m=track_length_m,
            skip=off_path,
        )
    snap["standings"] = _build_standings(
        ctx,
        mci.cars,
        view_plid=plid,
        session_mode=str(snap["session_mode"]),
        live=ctx.connected and not snap["capture_ended"],
        delayed=delayed,
        off_path=off_path,
        node_to_s_m=node_to_s_m,
        track_length_m=track_length_m,
        seam=seam,
        sector_book=sector_book,
        passages=passages,
    )
    view = next((c for c in mci.cars if c.player_id == plid), None) if plid is not None else None
    if view is not None:
        if view.player_id not in delayed:
            snap["view_local_driver"] = (
                not snap["capture_ended"]
                and not view.info & CCI_RETIRED
                and ctx.viewing_local_driver
            )
            # Only the confirmed local human's IS_NPL identifies the car for
            # Observer. A previous OutGauge sample may belong to another car.
            if snap["view_local_driver"]:
                snap["view_car_id"] = ctx.players[view.player_id].car_name or None
                stop = ctx.view_last_stop
                if stop is not None:
                    finish, start = stop
                    snap["view_last_stop"] = {
                        "plid": finish.player_id,
                        "laps_done": start.laps_done if start else None,
                        "num_stops": start.num_stops if start else None,
                        "stop_time_ms": finish.stop_time_ms,
                        "work": start.work if start else None,
                        "tyres": list(start.tyres) if start else None,
                        "fuel_add": start.fuel_add if start else None,
                    }
            _fill_view_car(
                snap,
                view,
                mci.cars,
                flags=set(ctx.flag_state.get(view.player_id, ())),
                delayed=delayed,
                node_to_s_m=node_to_s_m,
                track_length_m=track_length_m,
                passages=passages,
            )
        if snap["session_mode"] == "qualifying":
            # Standings are sorted by best time here. The first other
            # car is P1 unless the viewed driver leads, then it is P2.
            ref = next((row for row in snap["standings"] if not row["view"]), None)
            if ref is not None:
                snap["qualifying_ref_sectors_ms"] = sector_book.best_lap_sectors_ms(ref["plid"])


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
    last_sample_steer_rad: float | None = None,
    last_sample_pose: dict[str, float] | None = None,
    last_sample_accel_lat_ms2: float | None = None,
    last_sample_accel_lon_ms2: float | None = None,
    last_sample_tyres: list[dict[str, Any]] | None = None,
    tyre_laps: dict[str, Any] | None = None,
    tyre_trend: dict[str, Any] | None = None,
    pace_3_ms: int | None = None,
    fuel_burn_pct_per_lap: float | None = None,
    monotonic_ts: float = 0.0,
    delta_to_best_ms: int | None = None,
    predicted_lap_ms: int | None = None,
    spb_ms: int | None = None,
    fuel_laps_remaining: float | None = None,
    fuel_margin_laps: float | None = None,
    last_sample_pit_limiter: bool | None = None,
    last_sample_show_lights: int | None = None,
    speed_delta_ms_vs_best: float | None = None,
    node_to_s_m: list[float] | None = None,
    track_length_m: float = 0.0,
    ended: bool = False,
    seam: FinishLineSeam | None = None,
    sector_book: SectorBook | None = None,
    passages: PassageBook | None = None,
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

    Two more are for a view that is drawn between one snapshot and the next.
    ``cars_age_s`` is how old the places of the cars were already at ``ts``:
    InSim gives them on a clock of its own. ``game_pace`` is how fast the
    race goes: 1 like the clock, 0 in a pause, and what LFS says in a replay.

    ``seam`` is the capture's :class:`FinishLineSeam`: with it the
    standings of a race stay right while a car is between the origin of
    the ruler and the timing line. It is state kept from one snapshot to
    the next, so it must be the same object every time. ``sector_book`` is
    its :class:`SectorBook`, which keeps the best time of each sector lap
    after lap; without one every lap is read again for each snapshot.
    ``passages`` is its :class:`~.live_gaps.PassageBook`, for the gaps in
    seconds; without one they are a distance over the speed of the moment.
    """
    speed_delta_kmh = (
        float(speed_delta_ms_vs_best) * SPEED_MS_TO_KMH
        if speed_delta_ms_vs_best is not None
        else None
    )
    live = not ended and (ctx is None or ctx.connected)
    snap: dict[str, Any] = {
        "ts": round(float(monotonic_ts), 3),
        "capture_ended": bool(ended),
        "insim_connected": bool(ctx.connected) if ctx is not None else None,
        "armed": bool(armed),
        "samples": int(samples_count),
        "view_local_driver": False,
        "view_car_id": None,
        "view_last_stop": None,
        "view_position": None,
        "view_fuel_pct": _rounded(last_sample_fuel_pct, 2),
        **car_values(
            live=live,
            last_sample_speed_ms=last_sample_speed_ms,
            last_sample_rpm=last_sample_rpm,
            last_sample_gear=last_sample_gear,
            last_sample_throttle=last_sample_throttle,
            last_sample_brake=last_sample_brake,
            last_sample_clutch=last_sample_clutch,
            last_sample_steer_rad=last_sample_steer_rad,
            last_sample_pose=last_sample_pose,
            last_sample_accel_lat_ms2=last_sample_accel_lat_ms2,
            last_sample_accel_lon_ms2=last_sample_accel_lon_ms2,
        ),
        "tyres": _tyre_rows(last_sample_tyres),
        # The last whole laps, up to three: how many they are, the mean air
        # temperature of each tyre over them, and what the newest one changed.
        "tyre_laps": tyre_laps,
        # The whole laps of the picture of the pace: the grip each tyre kept in
        # hand over each of them and the air inside it sector by sector.
        "tyre_trend": tyre_trend,
        "pace_3_ms": pace_3_ms,
        "fuel_burn_pct_per_lap": _rounded(fuel_burn_pct_per_lap, 3),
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
        # Current OutGauge lamps. Zero means all off, None no live reading.
        "view_show_lights": last_sample_show_lights if live else None,
        "speed_delta_kmh_vs_best": _rounded(speed_delta_kmh, 2),
        "lap_averages_ms": {"stint": None, "clean": None, "total": None},
        "track": None,
        "weather": None,
        "session_mode": "practice",
        "session_generation": ctx.session_generation if ctx is not None else None,
        "game_pace": ctx.game_pace if ctx is not None else 1.0,
        # Laps of the race in progress; ``None`` outside a race by laps.
        "race_laps_total": None,
        # Sectors a lap is timed in (split lines + 1); ``None`` when the
        # track has no split line or LFS has not said.
        "num_sectors": None,
        "split_nodes": None,
        "view_previous_best_sectors_ms": None,
        "qualifying_ref_sectors_ms": None,
        "traffic": None,
        "cars_age_s": None,
        "standings": [],
        "cars": [],
    }
    if ctx is None:
        return snap
    _fill_race_state(
        snap,
        ctx,
        node_to_s_m=node_to_s_m,
        track_length_m=track_length_m,
        seam=seam,
        sector_book=sector_book,
        passages=passages,
    )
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
    "SECTOR_OWN_BEST",
    "SECTOR_PLAIN",
    "SECTOR_SESSION_BEST",
    "FinishLineSeam",
    "RadarCar",
    "SectorBook",
    "build_radar_cars",
    "build_snapshot",
    "car_values",
    "lap_sectors",
    "project_to_local",
    "write_snapshot_atomic",
]
