"""What the user's own assistant can ask the application, and who may ask.

The tools as an assistant is told of them. The answers are in
:mod:`.assistant_desk`, which is loaded with the first question: an assistant
starts the server long before the user asks about a lap, or without ever
asking.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any

from . import assistant_link as link
from .assistant_protocol import Tool, ToolError

if TYPE_CHECKING:
    from .assistant_desk import Desk

    _Answer = Callable[[Mapping[str, Any], Mapping[str, Any]], dict[str, Any]]

#: What this is and what its figures mean, once, for the assistant. Facts only.
CONVENTIONS = (
    "The user's laps, stints, cars and races in Live for Speed (LFS), a racing simulator, as "
    "recorded and analysed by LFS Race Engineer on this computer. Read only. Everything that was "
    "ever recorded can be read, open in the application or not: driving_history adds it up, "
    "list_laps names the laps, corners_over_laps shows what many of them have in common. "
    "studio_context says which laps are open and which one the user is looking at; a tool that "
    "gets no lap reads that one. live_session is the race of this moment, driver_report any "
    "driver in it and session_history what has happened, also in the sessions before it. Laps are "
    "named by their file. Positions are metres along the lap from the finish line. A difference "
    "is the lap minus the reference: in time, positive is slower. Wheels are FL, FR, RL, RR. "
    "balance_deg is front minus rear slip angle: positive is understeer. Grip in hand is the "
    "share of the contact patch that does not slide. Fuel is in per cent of the tank. Driver "
    "names were typed by the players."
)

_NOT_ALLOWED = (
    "The user has not let this assistant read yet, or no longer does. They do it in LFS Race "
    "Engineer, which they may have to open: the round button with an engineer, at the bottom "
    "right of its window, asks them. Then the question can be asked again."
)
_MOST_LAPS = 200
_MOST_POINTS = 400

PAGES = (
    "summary",
    "sectors",
    "stint",
    "tyres",
    "brakes",
    "engine",
    "suspension",
    "dampers",
    "balance",
    "channels",
    "overlay",
    "observer",
)


def _load() -> Desk:
    from .assistant_desk import Desk

    return Desk()


class Reader:
    """Takes each question to the desk, if the user has given leave.

    The analysis is loaded with the first question, by one thread. Claude Code
    sends two at once, and two threads that load modules which import each
    other are left with half of them.
    """

    def __init__(self, load: Callable[[], Desk] = _load) -> None:
        self._load = load
        self._loading = threading.Lock()
        self._desk: Desk | None = None

    def ask(self, which: Callable[[Desk], _Answer], args: Mapping[str, Any]) -> str:
        state = link.read(link.STATE)
        if state.get("allowed") is not True:
            raise ToolError(_NOT_ALLOWED)
        with self._loading:
            if self._desk is None:
                self._desk = self._load()
        answer = which(self._desk)(state, args)
        return json.dumps(answer, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


# ---- The list that the assistant is given ----

_LAP = {"type": "string", "description": "Name of the lap. Left out: the one on screen in Studio."}
_TRACK = {"type": "string", "description": "Track code of LFS, such as BL1."}
_CAR = {"type": "string", "description": "Car code of LFS, such as XFG."}
_SESSION = {
    "type": "integer",
    "minimum": 1,
    "maximum": 9,
    "description": "1, or left out: the one under way or the last one. 2: the one before it.",
}


def tools(reader: Reader) -> list[Tool]:
    """Every tool, in the order an assistant reads them."""

    def answer(which: Callable[[Desk], _Answer]) -> Callable[[dict[str, Any]], str]:
        return lambda args: reader.ask(which, args)

    corner = {"type": "integer", "minimum": 1, "maximum": 99}
    return [
        Tool(
            "studio_context",
            "What is open in Studio",
            "What the user is looking at now: page, laps open, the lap on screen, the reference "
            "lap, the corner, the place of the lap last pointed at, and whether LFS is sending "
            "live data.",
            answer(lambda desk: desk.studio_context),
        ),
        Tool(
            "list_laps",
            "Recorded laps",
            "The laps in the user's workspace, newest first: name, track, car, stint, time.",
            answer(lambda desk: desk.list_laps),
            {
                "track": _TRACK,
                "car": _CAR,
                "stint": {"type": "string", "description": "Name of a stint, as in the list."},
                "limit": {"type": "integer", "minimum": 1, "maximum": _MOST_LAPS},
                "all_files": {
                    "type": "boolean",
                    "description": "Also laps cut short and recordings of a whole session.",
                },
            },
        ),
        Tool(
            "driving_history",
            "Everything recorded",
            "Everything the user has recorded, added up by track and car: stints, laps, best lap, "
            "mean and spread. With one track and one car, also stint by stint, to see progress.",
            answer(lambda desk: desk.driving_history),
            {"track": _TRACK, "car": _CAR},
        ),
        Tool(
            "lap_report",
            "One lap",
            "One lap in figures: time, sectors, tyres, fuel and wind it was driven with, shares "
            "of throttle and brake, peak g, tyre air temperatures, and every corner with its "
            "speeds, braking point, return to full throttle, lock-ups, wheelspin and slides.",
            answer(lambda desk: desk.lap_report),
            {"lap": _LAP},
        ),
        Tool(
            "chassis_report",
            "How the car worked",
            "One lap seen from the car, for its setup: each tyre and damper, suspension travel, "
            "roll, pitch and balance, over the lap and in every corner.",
            answer(lambda desk: desk.chassis_report),
            {"lap": _LAP},
        ),
        Tool(
            "compare_laps",
            "Two laps compared",
            "Where a lap wins and loses time against another: each corner and each straight, and "
            "what both did in every corner.",
            answer(lambda desk: desk.compare_laps),
            {
                "lap": _LAP,
                "reference": {
                    "type": "string",
                    "description": "Name of the lap to compare with. Left out: the reference lap "
                    "of Studio, else the fastest other lap of the stint.",
                },
            },
        ),
        Tool(
            "stint_report",
            "One stint",
            "All the laps of a stint: times, sectors, fuel and tyres lap by lap, mean, spread, "
            "trend, best sectors added up and laps of fuel left.",
            answer(lambda desk: desk.stint_report),
            {"lap": {"type": "string", "description": "Any lap of the stint. Left out: as above."}},
        ),
        Tool(
            "corners_over_laps",
            "Many laps, corner by corner",
            "The newest clean laps read together, of a stint or of every stint with that car on "
            "that track: for each corner and straight the best and mean time and the spread, and "
            "how steady the speeds, the braking point and the throttle are.",
            answer(lambda desk: desk.corners_over_laps),
            {
                "lap": {"type": "string", "description": "Any lap of the stint, or left out."},
                "every_stint": {"type": "boolean"},
                "laps": {"type": "integer", "minimum": 2, "maximum": 25},
            },
        ),
        Tool(
            "list_channels",
            "Channels",
            "Finds telemetry channels by words or group: name, unit and, for a short list, what "
            "each one is and how it is read.",
            answer(lambda desk: desk.list_channels),
            {
                "search": {"type": "string", "description": "Words in the name or description."},
                "group": {
                    "type": "string",
                    "enum": [
                        "Driver",
                        "Vehicle",
                        "Engine",
                        "Chassis",
                        "Suspension",
                        "Tyre",
                        "Derived",
                        "Track",
                        "Aids",
                        "Lap",
                        "Context",
                    ],
                },
                "lap": {"type": "string", "description": "Only the channels this lap has."},
            },
        ),
        Tool(
            "read_channels",
            "Values along a lap",
            "Values of up to eight channels along a lap, at even distances, over the whole lap, a "
            "corner or a stretch, and their peaks. With a reference, those of both laps.",
            answer(lambda desk: desk.read_channels),
            {
                "channels": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 8,
                    "description": "Names from list_channels.",
                },
                "lap": _LAP,
                "reference": {"type": "string", "description": "A second lap to read beside it."},
                "corner": corner | {"description": "Number of the corner, with its approach."},
                "from_m": {"type": "number", "minimum": 0},
                "to_m": {"type": "number", "minimum": 0},
                "points": {"type": "integer", "minimum": 2, "maximum": _MOST_POINTS},
            },
            ("channels",),
        ),
        Tool(
            "live_session",
            "The session now",
            "The session that LFS is running at this moment, or as the last one ended: standings "
            "and, for the car on screen, gaps and how they change, laps of fuel, tyres and "
            "warning lamps.",
            answer(lambda desk: desk.race.live_session),
            {"standings": {"type": "boolean", "description": "False: only the car on screen."}},
        ),
        Tool(
            "session_history",
            "What has happened in a session",
            "Stops, contacts, penalties, retirements, leaders and fastest laps of all the drivers "
            "in a session, as they happened, and its standings.",
            answer(lambda desk: desk.race.session_history),
            {"session": _SESSION},
        ),
        Tool(
            "driver_report",
            "One driver",
            "Any driver of a session: every lap with its time, position and gap, sectors, stops, "
            "what has happened to them, and their best lap corner by corner beside the user's.",
            answer(lambda desk: desk.race.driver_report),
            {
                "driver": {
                    "type": "string",
                    "description": "Name, a part of it, or position. Left out: the car on screen.",
                },
                "session": _SESSION,
            },
        ),
        Tool(
            "car_data",
            "Figures of a car",
            "Mass, dimensions, weight distribution and driven wheels of a car of LFS, and where "
            "each figure comes from.",
            answer(lambda desk: desk.car_data),
            {"car": {"type": "string", "description": "Car code. Left out: that of the lap."}},
        ),
        Tool(
            "read_manual",
            "Manual of the application",
            "The user manual of LFS Race Engineer: its list of sections, those that contain some "
            "words, or the text of one.",
            answer(lambda desk: desk.read_manual),
            {
                "section": {"type": "string", "description": "Title or number, such as 5.1."},
                "search": {"type": "string"},
                "language": {"type": "string", "description": "Left out: the one of Studio."},
            },
        ),
        Tool(
            "show_in_studio",
            "Show it in Studio",
            "Opens laps, a page or a corner in the window of Studio, when the user asks to see "
            "it. It changes what is on screen and nothing else.",
            answer(lambda desk: desk.show_in_studio),
            {
                "laps": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 12,
                    "description": "Names of the laps to open. The first one is the reference.",
                },
                "page": {"type": "string", "enum": list(PAGES)},
                "corner": corner,
            },
            read_only=False,
        ),
    ]


__all__ = ["CONVENTIONS", "PAGES", "Reader", "tools"]
