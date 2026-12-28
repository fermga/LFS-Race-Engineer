"""Private shot selection for the spectator camera, independent of manual alerts.

A shot is a car and the reason to show it. Every reason is a rule of its own,
which offers its cars with a worth: the cars that run (``_cover``), the start
(``_witness_start``), the finish, a pass that is being completed
(``_follow_pass``), the battles (``_battles``, worth what ``_interest`` says),
a timed lap that improves (``timed_lap``) and what happens to a car
(``event``). ``select`` takes the best offer, and ``_keep_shot`` says how long
the shot on air is safe from it.

The shape is that of two programs that direct other simulators: a rule for
each reason, as in iRacingReplayDirector, and for a battle a sum of a few
named terms, as in Automobilista-2-Auto-Director. See CREDITS.md.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from typing import Any

from ..telemetry.observer_feed import driver_identity, unique_race_places

_Row = dict[str, Any]

# Seconds on air under normal conditions. A major incident or the closing
# sector of a race can interrupt a routine shot before this time.
_MIN_SHOT_S = {
    "strong": 10,
    "incident": 7,
    "track": 6,
    "pit": 6,
    "pass": 5,
    "finish": 3,
    "first": 7,
    "pole_final": 3,
    "improving_final": 3,
}
_ROTATE = ("quiet", "first", "battle")
#: Seconds a battle is seen from each of its views, one after the other.
BATTLE_VIEW_S = 6.0
#: Seconds the opening shot of a race is held once the cars leave the grid.
START_HOLD_S = 18.0
#: Seconds a shot waits for its car when LFS stops saying where it is.
LAG_HOLD_S = 2.0


@dataclass(frozen=True, slots=True)
class _Shot:
    target: int
    kind: str
    score: float
    front: int | None = None
    attacking: bool = False


def _running(row: _Row) -> bool:
    return (
        not row.get("pit")
        and not row.get("finished")
        and not row.get("events", {}).get("off_path")
        and row.get("speed_kmh") != 0
    )


def _separation(a: _Row, b: _Row) -> float:
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


class ShotPlanner:
    """Keep two filtered gaps per active battle and one coverage timestamp per car.

    Scores and durations are editorial preferences. Only BattleWatch can
    qualify a battle, and only timed splits can qualify an improving lap.
    """

    def __init__(self, mode: str = "") -> None:
        self.mode = mode
        self._grid = False
        self._on_track: set[int] = set()
        self._options: list[_Shot] = []
        self._gaps: dict[tuple[int, int], tuple[float, float]] = {}
        self._shown: dict[int, float] = {}
        self._shot: _Shot | None = None
        self._since = 0.0
        self._start: float | None = None
        self._hold_until = -math.inf
        self._duel: tuple[int, int] | None = None
        self._previous = 0.0
        self._drivers: dict[int, tuple[Any, ...]] = {}
        # Since when LFS has not said where each of the cars we know is.
        self._lost: dict[int, float] = {}

    @property
    def shot(self) -> tuple[str, int, int | None] | None:
        """The shot on air: its reason, its car and, in a battle, the car in front."""
        shot = self._shot
        return (shot.kind, shot.target, shot.front) if shot else None

    def view_turn(self, now: float) -> int:
        """Which turn of another view a battle that goes on is in: 1, 2, 3… and 0 in between.

        The view that was on and another one take turns of ``BATTLE_VIEW_S``.
        """
        shot = self._shot
        if shot is None or shot.kind != "battle":
            return 0
        turn = int((now - self._since) // BATTLE_VIEW_S)
        if turn % 2 == 0:
            return 0
        going = shot.target in self._lost or any(
            s.kind == "battle" and s.target == shot.target for s in self._options
        )
        return (turn + 1) // 2 if going else 0

    def opening(self, now: float) -> bool:
        """Is this the start of a race that was seen from the grid, with its shot still held?"""
        return self._start is not None and now - self._start < START_HOLD_S

    def prepare(self, state: _Row, rows: dict[int, _Row], leader: int | None, now: float) -> None:
        """Refresh private candidates before adding this frame's time-limited alerts."""
        self._options.clear()
        self._on_track.clear()
        # A car that lags has a row without a place, so it is not in ``rows``.
        # It is the same car, and usually back in a moment.
        late = {r["plid"]: r for r in state["rows"] if r.get("x") is None and r.get("plid")}
        self._lost = {p: self._lost.get(p, now) for p in late if p in self._drivers}
        here = rows | {p: late[p] for p in self._lost}
        drivers = {p: (driver_identity(r), r.get("stops")) for p, r in here.items()}
        changed = {p for p, key in self._drivers.items() if drivers.get(p) != key}
        self._drivers = drivers
        for p in changed:
            self._shown.pop(p, None)
        if self._shot and self._shot.target in changed:
            self._shot = None
        if self._duel and changed.intersection(self._duel):
            self._duel = None
            self._hold_until = -math.inf
        self._cover(rows, leader)
        if self.mode == "race":
            self._race(state, rows, leader, changed, now)
        self._previous = now

    def _cover(self, rows: dict[int, _Row], leader: int | None) -> None:
        """Every car that runs is worth a look, and more on its first timed lap."""
        # The public standings are ordered by position. In quiet periods show
        # the leader first, then cars with less recent coverage.
        for p, row in rows.items():
            if not _running(row):
                continue
            self._on_track.add(p)
            splits = len(row.get("current_sectors") or ())
            first_time = self.mode in ("practice", "qualifying") and not row.get("best_ms")
            if first_time and splits:
                self._options.append(_Shot(p, "first", 28 + 4 * splits))
            self._options.append(_Shot(p, "quiet", 6 if p == leader else 1))

    def _race(
        self, state: _Row, rows: dict[int, _Row], leader: int | None, changed: set[int], now: float
    ) -> None:
        session = state["session"]
        first = rows.get(leader or 0, {})
        lap, total = first.get("lap"), session.get("laps_total")
        splits = len(first.get("current_sectors") or ())
        self._witness_start(rows, first, lap, splits, now)
        final = bool(total and lap == total and _running(first))
        finish = final and bool(splits and splits + 1 == session.get("sectors"))
        if finish and leader:
            self._options.append(_Shot(leader, "finish", 200))

        self._follow_pass(state, rows, now)
        self._battles(state, rows, leader, changed, now, final=final, finish=finish)

    def _witness_start(
        self, rows: dict[int, _Row], first: _Row, lap: Any, splits: int, now: float
    ) -> None:
        """The opening shot is held for a start that was seen from the grid."""
        # Opening Auto mid-lap must not manufacture a standing start.
        speed = first.get("speed_kmh")
        if self._start is None and lap in (0, 1) and not splits and speed is not None:
            if self._grid and speed > 0:
                self._start = now
            elif speed == 0:
                self._grid = (
                    sum(r.get("speed_kmh") == 0 and not r.get("pit") for r in rows.values()) >= 2
                )

    def _battles(
        self,
        state: _Row,
        rows: dict[int, _Row],
        leader: int | None,
        changed: set[int],
        now: float,
        *,
        final: bool,
        finish: bool,
    ) -> None:
        """The car behind in each battle, worth more the closer and the faster it closes."""
        # A low-pass baseline plus official same-line deltas avoids inferring
        # closing speed from the difference between two adjacent MCI packets.
        battles = state.get("battles", ())
        involved = Counter(b[k] for b in battles for k in ("front", "rear"))
        dt = max(0.0, now - self._previous)
        fast, slow = 1 - math.exp(-dt / 0.6), 1 - math.exp(-dt / 3)
        gaps = {}
        for battle in battles:
            front, rear = battle["front"], battle["rear"]
            if front not in rows or rear not in rows:
                if (front, rear) in self._gaps and not changed.intersection((front, rear)):
                    gaps[front, rear] = self._gaps[front, rear]
                continue
            gap = battle["gap_ms"]
            # Position nodes are coarse and a negative interval can be
            # clamped to zero. Cross-check the cars' actual separation
            # before treating a timing tie as a wheel-to-wheel contest.
            metres = _separation(rows[front], rows[rear])
            if gap < 300 and metres > 30:
                continue
            recent, base = gap, gap
            if front not in changed and rear not in changed:
                recent, base = self._gaps.get((front, rear), (gap, gap))
            recent += (gap - recent) * fast
            base += (gap - base) * slow
            gaps[front, rear] = recent, base
            closing = max(-12, min(12, (base - recent) / 20))
            change = max(-5, min(5, -(battle.get("change_ms") or 0) / 40))
            group = 7 * (involved[front] + involved[rear] - 2)
            position = max(0, 7 - (rows[front].get("pos") or 7))
            score = 58 + max(0, 24 - recent / 50) + closing + change + group + position
            if front == leader and finish:
                self._options.append(_Shot(rear, "finish", 210, front))
            else:
                if front == leader and final:
                    score += 18
                # A short, rapidly closing gap or cars running side by side
                # justify an earlier cut. Do not count the same attack twice.
                closing_fast = metres < 20 and recent < 250 and base - recent > 100 and gap < 300
                alongside = metres < 6 and recent < 350 and gap < 300
                attack = closing_fast or alongside
                if recent < 500:
                    proximity = max(0, min(40, 7 * (10 - metres)))
                    score += max(proximity, 24 if closing_fast else 0)
                score = min(140, score)
                self._options.append(_Shot(rear, "battle", score, front, attack))
        self._gaps = gaps

    def _follow_pass(self, state: _Row, rows: dict[int, _Row], now: float) -> None:
        # BattleWatch drops the ordered pair as soon as the positions swap.
        # Remember the new order so a counterattack also gets its full exit.
        shot = self._shot
        if not shot:
            return
        if now >= self._hold_until:
            self._duel = (shot.front, shot.target) if shot.front else None
            if self._duel not in self._gaps:
                self._duel = None
        if not self._duel:
            return
        front, rear = self._duel
        if self._lost.keys() & {front, rear}:
            return
        if front not in self._on_track or rear not in self._on_track:
            self._duel = None
            self._hold_until = -math.inf
            return
        a, b = rows[front], rows[rear]
        if (
            a.get("pos")
            and b.get("pos")
            and b["pos"] + 1 == a["pos"]
            and a.get("laps_down") == b.get("laps_down")
            and _separation(a, b) < 20
            and not (a.get("blue") or b.get("blue"))
        ):
            valid = unique_race_places(state["rows"])
            if a["pos"] in valid and b["pos"] in valid:
                self._duel = rear, front
                self._hold_until = now + 5.0
                self._shot = _Shot(shot.target, "pass", shot.score)

    def timed_lap(self, kind: str, car: _Row, split: int, gain: int, sectors: int) -> None:
        speed = car.get("speed_kmh")
        if car["plid"] not in self._on_track or (speed is not None and speed < 10):
            return
        score = 101.0 if kind == "pole" else 60.0
        # A later split is more informative than a big gain early in the
        # lap. Keep the gain bonus below the value of one additional split.
        score += 9 * split + 7 * (-gain / (500 - gain))
        if split + 1 == sectors:
            score += 16
            kind += "_final"
        self._options.append(_Shot(car["plid"], kind, score))

    def event(self, kind: str, car: _Row, age: float) -> None:
        if kind == "incident":
            level = car["events"].get("impact")
            if level == "light":
                return
            kind = "strong" if level == "strong" else "incident"
            score = {"strong": 180, "medium": 101}.get(level, 65)
        elif kind == "pit":
            if self.mode != "race":
                return
            score = 54 if (car.get("pos") or 99) <= 3 else 32
        else:
            score = 24
        self._options.append(_Shot(car["plid"], kind, score - 3 * age))

    def select(self, current: int | None, now: float, *, immediate: bool = False) -> int | None:
        """Return at most one target. The director owns all InSim commands."""
        if not self._options or (current is None and not immediate):
            return None
        if current is None:
            # No car is on camera: the one being shown has left the track.
            self._shot = max(self._options, key=lambda s: s.score)
            self._since = now
            self._hold_until = -math.inf
            return self._shot.target
        if immediate or self._shot is None or current != self._shot.target:
            self._shot = _Shot(current, "quiet", 0)
            self._since = now
            self._hold_until = -math.inf
        shot = self._shot
        age = now - self._since
        self._shown[current] = now

        def priority(s: _Shot) -> tuple[float, float]:
            if immediate:
                return s.score, 0
            if s.kind.startswith(("pole", "improving")):
                # Resolve comparable early attempts by time off air. An
                # active last-sector attempt is protected in _keep_shot.
                recent = self._shown.get(s.target, -math.inf)
                bonus = 0.5 if s.target == current and age < 15 else 0
                return s.score + bonus, -recent
            if s.kind not in _ROTATE:
                return s.score + (6 if s.target == current else 0), 0
            last = self._shown.get(s.target, -math.inf)
            if s.target == current:
                # A challenger must offer a clear improvement at first. After
                # half a minute give other comparable fights a turn on screen.
                bonus = -15 if s.kind == "quiet" else max(-18, min(20, 72 - 3 * age))
            else:
                bonus = -max(0.0, 15 - (now - last) / 2)
            return s.score + bonus, -last

        best = max(self._options, key=priority)
        if best.target == current:
            if best.kind != "quiet":
                if best.kind != shot.kind:
                    self._since = now
                self._shot = best
            return None
        if not immediate and self._keep_shot(shot, best, age, now):
            return None
        self._shot = best
        self._since = now
        self._hold_until = -math.inf
        return best.target

    def _keep_shot(self, shot: _Shot, best: _Shot, age: float, now: float) -> bool:
        if best.kind == "strong" and shot.kind != "strong":
            return age < 2
        if best.kind == "finish":
            return age < 3 or (now < self._hold_until and shot.target == best.front)
        if shot.target in self._lost:
            return now - self._lost[shot.target] < LAG_HOLD_S
        if now < self._hold_until and shot.target in self._on_track:
            return True
        if shot.target not in self._on_track and shot.kind not in (
            "strong",
            "incident",
            "pit",
            "track",
        ):
            return age < 2
        if self.opening(now) and shot.kind != "strong":
            return True
        if shot.kind in ("pole_final", "improving_final") and any(
            s.target == shot.target and s.kind == shot.kind for s in self._options
        ):
            return not (shot.kind == "improving_final" and best.kind == "pole_final" and age >= 3)
        if best.kind == "pole_final" and shot.kind != "strong":
            return age < 3
        if best.attacking and shot.kind in ("quiet", "battle", "first"):
            return age < 5
        if best.kind == "pit" and shot.kind == "quiet":
            return age < 4
        if best.kind == "incident" and shot.kind in ("quiet", "pit", "track", "first"):
            return age < 3
        if shot.kind == "battle":
            active = any(s.kind == "battle" and s.target == shot.target for s in self._options)
            # A shot that is not urgent waits for both views of a battle that goes on
            # to have had their turn: the second one would be a glimpse before the cut.
            return age < (2 * BATTLE_VIEW_S if active else 9)
        return age < _MIN_SHOT_S.get(shot.kind, 9)
