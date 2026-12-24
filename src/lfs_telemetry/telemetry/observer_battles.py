"""Race battles and per-pair official intervals for the web Observer.

The live distance estimate can pick a close pair before its next split. Only
two LFS race clocks from the same timing line can add a point to its trace.
All viewers share this work, independent of the car selected in each browser.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from itertools import pairwise
from typing import Any

from .observer_feed import DriverKey, driver_identity, unique_race_places

_Row = dict[str, Any]
_Point = tuple[int, int, int]  # lap, split (zero at the finish), elapsed milliseconds
_Key = tuple[int, int, DriverKey, DriverKey, int, int]

# Display filters, not thresholds for a likely pass.
_ENTER_MS, _LEAVE_MS = 1000, 1300
_ENTER_S, _LEAVE_S = 2.0, 1.5
_MAX_PICKS, _RANK_S = 3, 2.0
_LOST_S = 4.0


def _running(row: _Row) -> bool:
    events = row.get("events") or {}
    return (
        (row.get("plid") or 0) > 0
        and (row.get("pos") or 0) > 0
        and (row.get("lap") or 0) > 0
        # Both coordinates are suppressed when MCI is delayed.
        and row.get("x") is not None
        and row.get("y") is not None
        and not row.get("pit")
        and not row.get("finished")
        and not row.get("yellow")
        and not row.get("blue")
        # Older live files have positions but no per-car speed.
        and (row.get("speed_kmh") is None or row["speed_kmh"] > 0)
        and not events.get("off_path")
        and not events.get("retired")
    )


def _interval(row: _Row) -> int | None:
    seconds = row.get("int_s")
    ms = seconds * 1000 if isinstance(seconds, (int, float)) else row.get("int_ms")
    return round(ms) if isinstance(ms, (int, float)) and math.isfinite(ms) and ms >= 0 else None


def _clock(row: _Row) -> _Point | None:
    # observer_state validates the point. Check its alignment with the
    # live lap, allowing IS_LAP and MCI to arrive in either order.
    point = row.get("checkpoint")
    if not point or not row["lap"] - 1 <= point[0] <= row["lap"]:
        return None
    return point[0], point[1], point[2]


def _next(previous: list[int], lap: int, sector: int, count: int) -> bool:
    """Never connect points across a missed split."""
    old_lap, old_sector, _ = previous
    if old_sector == 0:
        return lap == old_lap + 1 and (sector == 1 or (not count and sector == 0))
    if sector == 0:
        return lap == old_lap and (not count or old_sector == count - 1)
    return lap == old_lap and sector == old_sector + 1


@dataclass(slots=True)
class _Pair:
    laps: tuple[int, int]
    # The front car may have already passed another line when the rear
    # reaches this one. At most four readings, even for long races.
    clocks: dict[int, _Point] = field(default_factory=dict)
    trace: list[list[int]] = field(default_factory=list)
    close_at: float | None = None
    far_at: float | None = None
    active: bool = False
    gap: int = 0
    measured_at: float = 0.0
    smoothed: float | None = None

    def record(self, front: _Point | None, rear: _Point | None, count: int) -> None:
        if front is None:
            return
        self.clocks[front[1]] = front
        if rear is None:
            return
        lap, sector, elapsed = rear
        crossing = self.clocks.get(sector)
        if crossing is None or crossing[0] != lap:
            return
        gap = elapsed - crossing[2]
        if gap < 0:  # Previous order at this line, before a position change.
            self.trace = []
            return
        if self.trace:
            last = self.trace[-1]
            if last == [lap, sector, gap]:
                return
            if not _next(last, lap, sector, count):
                self.trace = []
        # Do not mutate a trace already published in an earlier state.
        self.trace = [*self.trace[-7:], [lap, sector, gap]]

    @property
    def change(self) -> int | None:
        return self.trace[-1][2] - self.trace[-2][2] if len(self.trace) > 1 else None

    def sample(self, gap: int, now: float, weight: float) -> None:
        self.gap = gap
        self.measured_at = now
        # Rank on live estimates. TimingWatch samples the displayed interval later.
        if self.smoothed is None:
            self.smoothed = gap
        else:
            self.smoothed += (gap - self.smoothed) * weight
        if self.active:
            if gap <= _LEAVE_MS:
                self.far_at = None
            elif self.far_at is None:
                self.far_at = now
            elif now - self.far_at >= _LEAVE_S:
                self.active = False
                self.close_at = self.far_at = None
        elif gap > _ENTER_MS:
            self.close_at = None
        elif self.close_at is None:
            self.close_at = now
        elif now - self.close_at >= _ENTER_S:
            self.active = True

    def score(self) -> float:
        # A shrinking official interval favours a pair of similar proximity.
        return (self.smoothed or 0) + max(-200, min(200, self.change or 0))


class BattleWatch:
    """Attach the last eight common intervals to each following car in a race."""

    def __init__(self) -> None:
        self._session: tuple[Any, ...] | None = None
        self._pairs: dict[_Key, _Pair] = {}
        self._picks: list[_Key] = []
        self._at = self._rank_at = 0.0
        self._replay_ms: int | None = None

    def update(self, state: _Row, now: float) -> list[_Row]:
        """Use monotonic seconds. A negative change_ms means the rear car gained."""
        session = state["session"]
        rows = state["rows"]
        for row in rows:
            row.pop("trace", None)
        replay = bool(session.get("replay"))
        identity = (session.get("track"), session.get("epoch"), session.get("laps_total"), replay)
        replay_ms = session.get("replay_ms") if replay else None
        rewound = (
            replay_ms is not None and self._replay_ms is not None and replay_ms < self._replay_ms
        )
        dt = now - self._at
        self._at = now
        race = state.get("live") and session.get("mode") == "race"
        if not race or identity != self._session or dt < 0 or dt > _LOST_S or rewound:
            self._pairs.clear()
            self._picks.clear()
            self._rank_at = now
            self._replay_ms = None
        self._session = identity
        if not race:
            return []
        if replay_ms is not None:
            self._replay_ms = replay_ms

        pairs: dict[_Key, _Pair] = {}
        weight = 1 - math.exp(-max(0.0, dt))  # One-second smoothing for any snapshot rate.
        known = unique_race_places(rows)
        running = [row if row.get("pos") in known and _running(row) else None for row in rows]
        for front, rear in pairwise(running):
            if (
                not front
                or not rear
                or rear["pos"] != front["pos"] + 1
                or front["plid"] == rear["plid"]
                or front["laps_down"] != rear["laps_down"]
            ):
                continue
            key = (
                front["plid"],
                rear["plid"],
                driver_identity(front),
                driver_identity(rear),
                front["stops"],
                rear["stops"],
            )
            pair = self._pairs.get(key)
            laps = front["lap"], rear["lap"]
            if pair and (
                laps[0] - pair.laps[0] not in (0, 1) or laps[1] - pair.laps[1] not in (0, 1)
            ):
                pair = None
            # A known close pair can straddle the timing line briefly.
            if laps[0] != laps[1] and (not pair or laps[0] != laps[1] + 1):
                continue
            ahead, behind = _clock(front), _clock(rear)
            if pair and pair.trace and (ahead is None or behind is None):
                continue  # Timing was lost. Start again from a fresh reading.
            gap = _interval(rear)
            if pair is None:
                pair = _Pair(laps)
            pair.laps = laps
            pair.record(ahead, behind, session.get("sectors", 0))
            if gap is None:
                # Without a distance table the official gap briefly disappears
                # as the two lap counters turn over at different moments.
                crossing = (
                    laps[0] != laps[1]
                    or (ahead and ahead[1] == 0 and behind and behind[1] != 0)
                    or (behind and behind[:2] == (laps[1], 0))
                )
                if not (crossing and pair.trace):
                    continue
                # Keep the trace but never announce a battle on an old clock.
                pair.gap = pair.trace[-1][2]
                if now - pair.measured_at > _LEAVE_S:
                    pair.active = False
                    pair.close_at = pair.far_at = None
            else:
                pair.sample(gap, now, weight)
            if pair.trace:
                rear["trace"] = pair.trace
            pairs[key] = pair
        self._pairs = pairs
        self._rank(now)
        return self._describe(self._picks)

    def camera_battles(self, current: int | None) -> list[_Row]:
        """Every active battle, ranked for Auto independently of the web shortlist."""
        active = [key for key, pair in self._pairs.items() if pair.active]
        # The current shot gets a 100 ms margin against tiny changes of order.
        active.sort(key=lambda k: self._pairs[k].score() - (100 if k[1] == current else 0))
        return self._describe(active)

    def _describe(self, keys: list[_Key]) -> list[_Row]:
        return [
            {
                "front": key[0],
                "rear": key[1],
                "gap_ms": self._pairs[key].gap,
                "change_ms": self._pairs[key].change,
            }
            for key in keys
        ]

    def _rank(self, now: float) -> None:
        pairs = self._pairs
        self._picks = [k for k in self._picks if k in pairs and pairs[k].active]
        if len(self._picks) == _MAX_PICKS and now < self._rank_at:
            return
        # Protect the current choices against small fluctuations. Keep the
        # order of retained rows so the targets do not jump under the pointer.
        candidates = [k for k, pair in pairs.items() if pair.active]
        candidates.sort(key=lambda k: pairs[k].score() - (100 if k in self._picks else 0))
        chosen = candidates[:_MAX_PICKS]
        self._picks = [k for k in self._picks if k in chosen]
        self._picks.extend(k for k in chosen if k not in self._picks)
        self._rank_at = now + _RANK_S
