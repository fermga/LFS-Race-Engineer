"""What has happened in each session of LFS, written down for the assistant to read it.

The live file says how things are now. What came before is only known to
whoever was looking: every lap of every car, who stopped, who hit whom. While
the user has an assistant connected, Studio hands each snapshot of the capture
to a :class:`SessionBook`, which keeps all that and writes it in two files for
the server of the assistant (:mod:`.assistant_race` reads them):
:data:`.assistant_link.NOW`, the session under way or the last one there was,
every couple of seconds, and :data:`.assistant_link.BOOK`, the ones before it,
each time one ends. So a race can also be gone over when it is over.

Everything is worked out by what the pages of Observer use, on threads of its
own: Studio hands over a snapshot that it has already read, and goes on.
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from collections.abc import Callable, Mapping
from typing import Any

from ..telemetry.observer_events import EventWatch
from ..telemetry.observer_feed import GapWatch, PlaceWatch, TyreWatch, observer_state
from . import assistant_link as link
from .observer_laps_feed import LapsFeed, rival_id

_LOG = logging.getLogger(__name__)

#: Sessions that are kept besides the last one.
_KEPT = 8
#: Things that happened in a session. The newest ones stay.
_LINES = 400
#: How often a snapshot is looked at for what has changed (s), and is written.
_LOOK_S = 0.5
_WRITE_S = 2.0

#: What is kept of the state that Observer paints: of the session, of each car
#: and of the car on screen. The rest is where things go on the page.
_SESSION = ("track", "mode", "epoch", "laps_total", "leader_lap", "cars")
_ROW = (
    "plid",
    "name",
    "pos",
    "grid_pos",
    "lap",
    "last_ms",
    "best_ms",
    "pace_3_ms",
    "gap_s",
    "gap_ms",
    "int_s",
    "int_ms",
    "laps_down",
    "pit",
    "stops",
    "penalty",
    "blue",
    "yellow",
    "finished",
    "sectors",
    "current_sectors",
    "best_lap_sectors_ms",
)
_ME = (
    "row",
    "ahead",
    "behind",
    "speed_kmh",
    "gear",
    "warnings",
    "tyres",
    "pace_3_ms",
    "lap_ms",
    "delta_ms",
    "fuel_pct",
    "fuel_laps",
    "fuel_burn_pct_per_lap",
    "fuel_margin_laps",
    "last_stop",
)
#: What is kept of something that happens. The colours of a name say nothing.
_EVENT = ("name", "lap", "kind", "value", "impact", "closing_kmh", "zones", "previous")
#: A lap of a car, which goes with its other laps.
_TIMED = frozenset({"lap", "best", "fastest"})
#: What has no line of its own: what every car does all the time.
_PASSING = frozenset(
    {"lap", "best", "split", "off_path", "blue", "blue_clear", "yellow_clear", "pit_exit"}
)
#: What is kept of each corner of the best lap of a car.
CORNER = ("n", "time_ms", "entry_kmh", "min_kmh", "exit_kmh", "slows_m")
#: And of each of its laps.
LAP = ("lap", "time_ms", "pos", "gap_s", "laps_down", "stops")


def _picture(state: Mapping[str, Any], snapshot: Mapping[str, Any]) -> dict[str, Any]:
    me, fastest = state["me"], state["fastest"]
    return {
        "session": {name: state["session"].get(name) for name in _SESSION},
        "rows": [
            {name: row.get(name) for name in _ROW} | {"retired": bool(row["events"].get("retired"))}
            for row in state["rows"]
        ],
        "me": me
        and {name: me.get(name) for name in _ME} | {"tyre_trend": snapshot.get("tyre_trend")},
        "fastest": fastest and {"name": fastest["name"], "ms": fastest["ms"]},
        "flags": state["flags"],
    }


def _paired(events: list[dict[str, Any]]) -> list[tuple[dict[str, Any], str]]:
    """Each event, and the other driver where two of them are the two sides of one contact.

    LFS says a contact of both cars, with the speed that they closed at.
    """
    sides: dict[Any, list[dict[str, Any]]] = {}
    for event in events:
        if event["kind"] == "contact":
            sides.setdefault(event.get("closing_kmh"), []).append(event)
    pairs = [pair for speed, pair in sides.items() if speed is not None and len(pair) == 2]
    others = {id(one): other["name"] for one, other in pairs}
    left_out = {id(other) for _one, other in pairs}
    return [(event, others.get(id(event), "")) for event in events if id(event) not in left_out]


class SessionBook:
    """Keeps the book of a capture while its snapshots arrive. Another capture has another one.

    *clock* tells how long things take, and *now* the time they are stamped with.
    """

    def __init__(
        self,
        *,
        clock: Callable[[], float] = time.monotonic,
        now: Callable[[], float] = time.time,
    ) -> None:
        self._clock, self._wall = clock, now
        self._work: queue.SimpleQueue[tuple[float, float, Mapping[str, Any]] | None] = (
            queue.SimpleQueue()
        )
        self._thread: threading.Thread | None = None
        self._looked = 0.0
        # The best lap of each car is put together by the feed of the engineer's
        # page, on its own thread. It hands them to ``set_lap``.
        self._feed = LapsFeed(self)
        self._lock = threading.Lock()
        self._own: dict[str, Any] | None = None
        self._bests: dict[str, dict[str, Any]] = {}
        # From here on, only the thread of the book.
        self._watches = PlaceWatch(), GapWatch(), TyreWatch()
        self._events = EventWatch()
        self._newest: dict[str, Any] | None = None
        self._which: tuple[Any, ...] | None = None
        self._now: dict[str, Any] = {}
        self._earlier: list[dict[str, Any]] = []
        self._written: float | None = None
        self._stumbled = False

    # ----- For Studio -----------------------------------------------

    def watch(self, snapshot: Mapping[str, Any], lap_file: str = "") -> None:
        """A snapshot, which nobody changes any more, and the newest lap file. Returns at once."""
        if not snapshot:
            return
        self._feed.offer(lap_file)
        # Every one of them: a lap of another car is the places it was seen at.
        self._feed.watch(snapshot)
        clock = self._clock()
        if self._thread is not None and clock - self._looked < _LOOK_S:
            return
        self._looked = clock
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="assistant-book", daemon=True)
            self._thread.start()
        self._work.put((clock, self._wall(), snapshot))

    def close(self) -> None:
        """Write what is left and stop."""
        self._feed.close()
        thread, self._thread = self._thread, None
        if thread is not None:
            self._work.put(None)
            thread.join(timeout=5.0)

    # ----- For the feed of the laps, on its thread ------------------

    def set_lap(self, lap_id: int | str, document: dict[str, Any]) -> None:
        told = {
            "lap": document.get("lap"),
            "time_ms": document["time_ms"],
            "corners": [
                [corner.get(name) for name in CORNER] for corner in document["corners"] if corner
            ],
        }
        with self._lock:
            if isinstance(lap_id, str):
                self._bests[lap_id] = told
            elif self._own is None or told["time_ms"] < self._own["time_ms"]:
                self._own = told

    def set_laps(self, listing: dict[str, Any] | None) -> None:
        with self._lock:
            if listing is None:
                self._own = None
            named = {rival["id"] for rival in (listing or {}).get("rivals") or ()}
            self._bests = {name: lap for name, lap in self._bests.items() if name in named}

    # ----- The thread of the book -----------------------------------

    def _run(self) -> None:
        # The last session that was written, by another capture: an earlier one now.
        self._now = link.read(link.NOW)
        self._earlier = [
            session
            for session in link.read(link.BOOK).get("sessions") or ()
            if isinstance(session, dict)
        ]
        while (work := self._work.get()) is not None:
            try:
                self._take(*work)
            except Exception:  # a snapshot that is not understood does not end the book
                if not self._stumbled:
                    self._stumbled = True
                    _LOG.exception("a snapshot could not be written down")
        if self._which is not None:
            link.write(link.NOW, self._now)

    def _take(self, clock: float, at: float, snapshot: Mapping[str, Any]) -> None:
        places, gaps, tyres = self._watches
        state = observer_state(
            snapshot, places.update(snapshot), gaps.update(snapshot), tyres.update(snapshot)
        )
        if not state["live"]:
            return
        session = state["session"]
        which = session["track"], session["mode"], session["epoch"]
        if which != self._which:
            self._turn_over(at)
            self._which = which
        self._now |= {"at": at, "picture": _picture(state, snapshot)}
        if (me := state["me"]) and snapshot.get("view_local_driver") is True:
            self._now["user"] = state["rows"][me["row"]]["name"]
        self._note(state, self._events.update(state, clock))
        if self._written is None or clock - self._written >= _WRITE_S:
            self._written = clock
            link.write(link.NOW, self._now)

    def _turn_over(self, at: float) -> None:
        """Another session begins. The one before it is kept if somebody drove a lap in it."""
        if (self._now.get("picture") or {}).get("fastest"):
            self._earlier = [self._now, *self._earlier][:_KEPT]
            link.write(link.BOOK, {"sessions": self._earlier})
        # The user is the driver at the wheel on this PC, and nobody while they only watch.
        self._now = {"began": at, "user": None, "log": [], "cars": {}}
        self._newest = self._written = None

    def _car(self, plid: int, name: str) -> dict[str, Any]:
        """What is kept of a driver. LFS can give his number to another one in the same session."""
        car: dict[str, Any] = self._now["cars"].setdefault(
            f"{plid} {name}", {"driver": name, "laps": [], "off_road": 0}
        )
        return car

    def _note(self, state: Mapping[str, Any], events: list[dict[str, Any]]) -> None:
        """Take in what is new in *events*, which has the newest first."""
        fresh = []
        for event in events:
            if event is self._newest:
                break
            fresh.append(event)
        if fresh:
            self._newest = fresh[0]
        fresh.reverse()
        rows = {(row["plid"], row["name"]): row for row in state["rows"] if row["plid"]}
        log = self._now["log"]
        for event, other in _paired(fresh):
            kind, driver = event["kind"], (event["plid"], event["name"])
            if kind in _TIMED and (row := rows.get(driver)):
                laps = self._car(*driver)["laps"]
                number, last = event["lap"], laps[-1][0] if laps else None
                # Which lap it was is not always told. It is the one after the last one,
                # when the car is on it still or has just begun the next.
                if number is None and last and row["lap"] in (last + 1, last + 2):
                    number = last + 1
                lap = {**row, "lap": number, "time_ms": event["value"]}
                laps.append([lap[name] for name in LAP])
            elif kind == "off_path":
                self._car(*driver)["off_road"] += 1
            if kind not in _PASSING:
                told = {name: event[name] for name in _EVENT if name in event}
                if other:
                    told["with"] = other
                log.insert(0, told | {"at": round(self._now["at"])})
        del log[_LINES:]
        with self._lock:
            own, bests = self._own, self._bests
        self._now["own_best"] = own
        for (plid, name), row in rows.items():
            car, best = self._car(plid, name), own if row["me"] else bests.get(rival_id(plid))
            # The feed is on a thread of its own, and the lap it has can be of another session.
            if best is not None and any(lap[1] == best["time_ms"] for lap in car["laps"]):
                car["best"] = best


__all__ = ["CORNER", "LAP", "SessionBook"]
