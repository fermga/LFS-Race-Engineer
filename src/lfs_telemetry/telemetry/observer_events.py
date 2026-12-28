"""A bounded session log shared by everyone watching the same Observer server."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, NamedTuple

from .observer_feed import LOST_S

_LIMIT = 40
_Driver = tuple[int, str]
_Entry = tuple[int, int | str]
_Event = dict[str, Any]


class _Sample(NamedTuple):
    name: str
    handovers: int
    lap: int | None
    last_ms: int | None
    best_ms: int | None
    pit: bool
    stops: int
    penalty: str
    finished: bool
    retired: bool
    notices: dict[str, _Event] | None
    split_count: int | None


def _notices(row: Mapping[str, Any]) -> dict[str, _Event]:
    """Only public notices. A relative impact speed says nothing about damage."""
    events = row["events"]
    notices: dict[str, _Event] = {}
    kind = events.get("incident")
    if kind == "wall":
        notices[kind] = {}
    elif kind in ("contact", "object"):
        notices[kind] = {k: events[k] for k in ("impact", "closing_kmh") if k in events}
    repair = events.get("repair")
    if repair in ("repairing", "repaired"):
        notices[repair] = {"zones": list(events["zones"])} if events.get("zones") else {}
    if events.get("off_path"):
        notices["off_path"] = {}
    for flag in ("blue", "yellow"):
        if row[flag]:
            notices[flag] = {}
    return notices


def _sample(row: Mapping[str, Any], before: _Sample | None) -> _Sample:
    # Keep the last confirmed takeover count through delayed or older
    # pictures. A spelling change alone is never evidence of a handover.
    handovers = before.handovers if before else 0
    handover = row.get("handover")
    if type(row.get("entry_id")) is int and isinstance(handover, Mapping):
        reported = handover.get("count")
        if type(reported) is int and reported > handovers:
            handovers = reported
    # A missing MCI position suppresses flags and brief notices. Preserve
    # the last reliable set across a delay but keep independent InSim facts.
    notices = before.notices if before else None
    split_count = before.split_count if before else None
    retired = bool(row["events"].get("retired"))
    if row["x"] is not None:
        notices = _notices(row)
        # A delayed MCI can briefly hide the whole prefix of timed sectors.
        # Only a new lap can restart that sequence at the first split.
        count = len(row["current_sectors"] or ())
        if before and row["lap"] == before.lap and row["last_ms"] == before.last_ms:
            count = max(count, before.split_count or 0)
        split_count = count
    elif before:
        # A missing MCI report cannot undo an already confirmed retirement.
        retired = retired or before.retired
    return _Sample(
        row["name"],
        handovers,
        row["lap"],
        row["last_ms"],
        row["best_ms"],
        row["pit"],
        row["stops"],
        row["penalty"],
        row["finished"],
        retired,
        notices,
        split_count,
    )


def _event(driver: _Driver, lap: int | None, kind: str, value: str | int | None = None) -> _Event:
    event: _Event = {"plid": driver[0], "name": driver[1], "lap": lap or None, "kind": kind}
    if value is not None:
        event["value"] = value
    return event


def _handover(driver: _Driver, change: Mapping[str, Any]) -> _Event:
    # Only the last reported swap is known if several occurred between
    # pictures. The current lap and the last name seen may both be wrong.
    event = _event(driver, change.get("lap"), "handover")
    event["previous"] = change.get("previous")
    if event["previous"] and (runs := change.get("previous_runs")):
        event["previous_runs"] = [part.copy() for part in runs]
    return event


def _status_changes(driver: _Driver, before: _Sample, sample: _Sample) -> list[_Event]:
    changes: list[_Event] = []
    lap = sample.lap
    if sample.pit != before.pit and not sample.finished:
        changes.append(_event(driver, lap, "pit" if sample.pit else "pit_exit"))
    if sample.stops > before.stops:
        changes.append(_event(driver, lap, "stop", sample.stops))
    if sample.penalty != before.penalty:
        if sample.penalty:
            changes.append(_event(driver, lap, "penalty", sample.penalty))
        else:
            changes.append(_event(driver, lap, "penalty_clear", before.penalty))
    # Retirement can arrive after the car has vanished from the MCI map.
    if sample.retired and not before.retired:
        changes.append(_event(driver, lap, "retired"))
    if sample.notices is not None and before.notices is not None:
        for flag in ("blue", "yellow"):
            if flag in before.notices and flag not in sample.notices:
                changes.append(_event(driver, lap, flag + "_clear"))
        for kind, details in sample.notices.items():
            if before.notices.get(kind) != details:
                changes.append(_event(driver, lap, kind) | details)
    return changes


def _lap_event(
    driver: _Driver,
    before: _Sample,
    sample: _Sample,
    row: Mapping[str, Any],
    record_ms: int | None,
) -> _Event | None:
    # Only a new positive IS_LAP time confirms a timed lap. An MCI counter
    # can advance first, or jump after a delay, with the old time still shown.
    ms = sample.last_ms
    if before.finished or not ms or ms <= 0 or ms == before.last_ms:
        return None
    if ms == sample.best_ms == record_ms:
        kind = "fastest"
    elif ms == sample.best_ms and before.best_ms and ms < before.best_ms:
        kind = "best"
    else:
        kind = "lap"
    # A finish checkpoint gives the completed lap directly. If timing and
    # position changed in different pictures, avoid guessing the lap number.
    point = row.get("checkpoint")
    completed = point[0] if point and point[1] == 0 else None
    if completed is None and before.lap and sample.lap == before.lap + 1:
        completed = before.lap
    return _event(driver, completed, kind, ms)


class EventWatch:
    """Record changes to observer_state, independently of the selected car.

    The first live picture after startup or a gap is a baseline. Each update
    returns a read-only list, newest first. Its identity changes only when
    there is something new to publish, including a session reset.
    """

    def __init__(self) -> None:
        self._events: list[_Event] = []
        self._previous: dict[_Entry, _Sample] = {}
        self._leader: _Entry | None = None
        self._best_ms: int | None = None
        self._session: tuple[Any, ...] | None = None
        self._lap = 0
        self._clock = 0.0
        self._replay: bool | None = None
        self._replay_ms: int | None = None

    def update(self, state: Mapping[str, Any], now: float) -> list[_Event]:
        """Accept one Observer picture and the monotonic time in seconds."""
        if not state["live"]:
            self._previous.clear()
            self._leader = None
            return self._events

        session = state["session"]
        race = session["mode"] == "race"
        # A first snapshot can precede the replay status. Only a confirmed
        # switch between live and replay establishes a different source.
        replay = session.get("replay")
        switched = replay is not None and self._replay is not None and replay != self._replay
        identity = (session["track"], session["mode"], session.get("epoch"))
        replay_ms = session.get("replay_ms") if replay else None
        rewound = (
            replay_ms is not None and self._replay_ms is not None and replay_ms < self._replay_ms
        )
        lap = session["leader_lap"]
        # Older snapshots lack a session ID. A missing leader alone can
        # reduce the lap count, so also require a return to an untimed grid.
        restart = race and self._lap > 1 and lap == 1 and not state["fastest"]
        if identity != self._session or now < self._clock or restart or rewound or switched:
            if self._events:
                self._events = []
            self._previous.clear()
            self._leader = None
            self._best_ms = None
            self._replay = None
            self._replay_ms = None
        elif now - self._clock > LOST_S:
            self._previous.clear()
            self._leader = None
        self._session, self._clock, self._lap = identity, now, lap
        if replay is not None:
            self._replay = replay
        if replay_ms is not None:
            self._replay_ms = replay_ms

        fastest = state["fastest"]
        best = fastest["ms"] if fastest else None
        record_ms = None
        if best is not None and (self._best_ms is None or best < self._best_ms):
            self._best_ms = best
            record_ms = best

        current: dict[_Entry, _Sample] = {}
        changes: list[_Event] = []
        leaders: list[_Entry] = []
        for row in state["rows"]:
            if not row["plid"]:
                continue
            driver = (row["plid"], row["name"])
            # The car keeps its race position, stop count and penalties
            # across a driver swap. Older snapshots have no entry ID.
            entry_id = row.get("entry_id")
            entry = (driver[0], entry_id) if type(entry_id) is int else driver
            if entry in current:
                continue  # At most one set of changes per car in this picture.
            before = self._previous.get(entry)
            if before and before.lap and row["lap"] is not None and row["lap"] < before.lap:
                # The same name and PLID can be reused after a reset.
                before = None
            sample = current[entry] = _sample(row, before)
            if race and row["pos"] == 1:
                leaders.append(entry)
            if before is None:
                continue
            if sample.handovers > before.handovers:
                changes.append(_handover(driver, row["handover"]))
            changes.extend(_status_changes(driver, before, sample))
            if (
                before.split_count is not None
                and sample.split_count is not None
                and sample.split_count > before.split_count
                and sample.lap == before.lap
                and sample.last_ms == before.last_ms
                and not sample.pit
                and not sample.finished
            ):
                for i, sector in enumerate(row["current_sectors"] or (), 1):
                    if i > before.split_count:
                        changes.append(
                            _event(driver, sample.lap, "split", sector["ms"]) | {"sector": i}
                        )
            timed = _lap_event(driver, before, sample, row, record_ms)
            if timed:
                changes.append(timed)
                if timed["kind"] == "fastest":
                    record_ms = None
            if sample.finished and not before.finished:
                # IS_FIN confirms the flag. The MCI position can be missing
                # or duplicated during an update and is not a final result.
                pos = row["pos"]
                reliable = (
                    race
                    and row["x"] is not None
                    and pos
                    and pos > 0
                    and sum(other["pos"] == pos for other in state["rows"]) == 1
                )
                changes.append(_event(driver, sample.lap, "finish", pos if reliable else None))

        # Separate MCI packets can briefly show two P1s. Keep the last
        # unambiguous leader until the order settles, provided both cars
        # are still present. A driver leaving is not an overtake.
        leader = leaders[0] if len(leaders) == 1 else None
        if (
            leader is not None
            and leader != self._leader
            and leader in self._previous
            and self._leader in current
            and not state["flags"]["finish"]
        ):
            leading = current[leader]
            changes.append(_event((leader[0], leading.name), leading.lap, "leader"))
        if leader is not None or self._leader not in current:
            self._leader = leader
        self._previous = current
        if changes:
            # Freeze the colours at the event. A later name change, departure
            # or reassignment of the same PLID cannot repaint the session log.
            colours = {
                (r["plid"], r["name"]): r["name_runs"] for r in state["rows"] if r.get("name_runs")
            }
            at_ms = session.get("replay_ms" if session.get("replay") else "clock_ms")
            for event in changes:
                if type(at_ms) is int and at_ms >= 0:
                    event["at_ms"] = at_ms
                if runs := colours.get((event["plid"], event["name"])):
                    event["name_runs"] = [part.copy() for part in runs]
            self._events = (changes[::-1] + self._events)[:_LIMIT]
        return self._events
