"""What an assistant is told of the sessions of LFS: how one goes, and what happened in it.

It is read from what Studio writes down while an assistant is connected
(:mod:`.assistant_book`): the session under way, or the last one there was, and
a few before it. An answer says when it is of. The names that the players typed
are only ever values.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from ..telemetry.constants import WHEEL_ORDER_CANON
from ..telemetry.finite import finite
from . import assistant_link as link
from .assistant_book import CORNER, LAP
from .assistant_protocol import ToolError
from .assistant_values import moment, rounded, seconds, table

#: Studio writes the session under way every couple of seconds. This long after
#: (s), LFS or the capture has stopped, or the game is paused.
_LIVE_S = 8.0
#: What goes in an answer, the newest: things that happened, and laps of a driver.
_MOST_LINES = 120
_MOST_LAPS = 120

#: How each thing that happens is said, and which of its figures goes with it.
_HAPPENED = {
    "pit": "goes into the pits",
    "stop": "pit stop (its number)",
    "penalty": "gets a penalty",
    "penalty_clear": "has no penalty any more",
    "retired": "retires",
    "yellow": "is slow or stopped where it is a danger",
    "contact": "contact with another car (which one, and closing speed)",
    "object": "hits an object (closing speed)",
    "wall": "hits a wall",
    "repairing": "is being repaired",
    "repaired": "has been repaired",
    "fastest": "fastest lap of the session (s)",
    "finish": "takes the chequered flag (position)",
    "leader": "takes the lead",
    "handover": "takes over the car from",
}


class RaceDesk:
    """Answers about the sessions. *now* is the clock that Studio stamps what it writes with."""

    def __init__(self, now: Callable[[], float]) -> None:
        self._now = now

    # ----- What Studio has written ----------------------------------

    @staticmethod
    def _sessions() -> list[dict[str, Any]]:
        """The session under way, or the last one, and those before it. The newest first."""
        found = [link.read(link.NOW), *(link.read(link.BOOK).get("sessions") or ())]
        return [one for one in found if isinstance(one, dict) and one.get("picture")]

    def _is_live(self, session: Mapping[str, Any]) -> bool:
        return abs(self._now() - session["at"]) <= _LIVE_S

    def live(self) -> bool:
        """LFS is sending data at this moment."""
        now = link.read(link.NOW)
        return bool(now.get("picture")) and self._is_live(now)

    def _session(self, args: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        """The session that is asked about, and what every answer says of it."""
        found = self._sessions()
        if not found:
            raise ToolError(
                "No session of LFS has been written down yet. Studio does it while LFS runs and "
                "Studio captures, also when it captures for the overlay only."
            )
        number = int(args.get("session") or 1)
        if number > len(found):
            raise ToolError(f"Studio has kept {len(found)} sessions. 1 is the last one.")
        session = found[number - 1]
        facts = session["picture"]["session"]
        return session, {
            "session": number,
            "sessions_kept": len(found),
            "live": number == 1 and self._is_live(session),
            "written_down_since": moment(session["began"]),
            "as_of": moment(session["at"]),
            "kind": facts["mode"],
            "track": facts["track"],
            "lap": facts["leader_lap"] or None,
            "laps_in_all": facts["laps_total"],
            "cars": facts["cars"],
            "the_user_drives_as": session["user"],
        }

    # ----- Answers --------------------------------------------------

    def live_session(self, _state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        session, answer = self._session({})
        seen = session["picture"]
        rows, me = seen["rows"], seen["me"]
        answer |= {
            "yellow_flag_for": seen["flags"]["yellow"],
            "race_is_over": seen["flags"]["finish"],
            "fastest_lap": seen["fastest"]
            and {"driver": seen["fastest"]["name"], "time_s": seconds(seen["fastest"]["ms"])},
            "car_on_screen": None if me is None else _own_car(me, rows[me["row"]]),
        }
        if args.get("standings", True):
            answer["standings"] = table(
                (
                    "position",
                    "driver",
                    "started",
                    "lap",
                    "last_lap_s",
                    "best_lap_s",
                    "mean_of_three_s",
                    "gap_to_first_s",
                    "gap_to_the_next_s",
                    "laps_down",
                    "in_the_pits",
                    "stops",
                    "penalty",
                    "finished",
                ),
                [
                    (
                        row["pos"],
                        row["name"],
                        row["grid_pos"],
                        row["lap"],
                        seconds(row["last_ms"]),
                        seconds(row["best_ms"]),
                        seconds(row["pace_3_ms"]),
                        _gap(row, "gap"),
                        _gap(row, "int"),
                        row["laps_down"],
                        row["pit"],
                        row["stops"],
                        row["penalty"] or None,
                        row["finished"],
                    )
                    for row in rows
                ],
            )
        return answer

    def session_history(self, _state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        session, answer = self._session(args)
        cars = session["cars"]
        rows = []
        for row in session["picture"]["rows"]:
            car = cars.get(f"{row['plid']} {row['name']}") or {}
            times = [lap[LAP.index("time_ms")] for lap in car.get("laps") or ()]
            rows.append(
                (
                    row["pos"],
                    row["name"],
                    row["grid_pos"],
                    row["lap"],
                    seconds(row["best_ms"]),
                    len(times),
                    seconds(sorted(times)[len(times) // 2]) if times else None,
                    _gap(row, "gap"),
                    row["laps_down"],
                    row["stops"],
                    row["penalty"] or None,
                    car.get("off_road"),
                    row["finished"],
                    row["retired"],
                )
            )
        present = {row["name"] for row in session["picture"]["rows"]}
        lines = session["log"]
        return answer | {
            "standings": table(
                (
                    "position",
                    "driver",
                    "started",
                    "lap",
                    "best_lap_s",
                    "laps_written_down",
                    "median_of_those_s",
                    "gap_to_first_s",
                    "laps_down",
                    "stops",
                    "penalty",
                    "times_off_the_road",
                    "finished",
                    "retired",
                ),
                rows,
            ),
            "drivers_who_left": sorted(
                {car["driver"] for car in cars.values() if car["laps"]} - present
            ),
            "newest_first": True,
            "what_happened": _told(lines[:_MOST_LINES]),
            "earlier_things_left_out": max(0, len(lines) - _MOST_LINES),
        }

    def driver_report(self, _state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        session, answer = self._session(args)
        name, row = _find(session, args.get("driver"))
        car: Mapping[str, Any] = next(
            (
                car
                for key, car in session["cars"].items()
                if (key == f"{row['plid']} {name}" if row else car["driver"] == name)
            ),
            {"laps": [], "off_road": None},
        )
        answer |= {"driver": name, "still_there": row is not None}
        if row is not None:
            answer |= {
                "position": row["pos"],
                "started": row["grid_pos"],
                "on_lap": row["lap"],
                "finished": row["finished"],
                "retired": row["retired"],
                "in_the_pits": row["pit"],
                "stops": row["stops"],
                "penalty": row["penalty"] or None,
                "gap_to_first_s": _gap(row, "gap"),
                "gap_to_the_next_s": _gap(row, "int"),
                "laps_down": row["laps_down"],
                "last_lap_s": seconds(row["last_ms"]),
                "last_lap_sectors_s": _sectors(row["sectors"]),
                "best_lap_s": seconds(row["best_ms"]),
                "best_lap_sectors_s": [seconds(ms) for ms in row["best_lap_sectors_ms"] or ()],
                "this_lap_sectors_s": _sectors(row["current_sectors"]),
            }
        laps = car["laps"]
        answer |= {
            "times_off_the_road": car["off_road"],
            "laps_left_out": max(0, len(laps) - _MOST_LAPS),
            "laps": table(
                ("lap", "time_s", "position", "gap_to_first_s", "laps_down", "stops_so_far"),
                [
                    (number, seconds(ms), place, rounded(gap, 1), down, stops)
                    for number, ms, place, gap, down, stops in laps[-_MOST_LAPS:]
                ],
            ),
            "newest_first": True,
            "what_happened": _told(
                [line for line in session["log"] if name in (line["name"], line.get("with"))][
                    :_MOST_LINES
                ]
            ),
        }
        if best := car.get("best"):
            answer |= _beside(best, session.get("own_best"))
        return answer


# ---- How each thing is said ----


def _gap(row: Mapping[str, Any], which: str) -> float | int | None:
    """The gap of a race in seconds, or the one between two lap times."""
    gap = finite(row.get(f"{which}_s"))
    return rounded(gap, 1) if gap is not None else seconds(row.get(f"{which}_ms"))


def _sectors(cells: Sequence[Mapping[str, Any]] | None) -> list[float | None]:
    return [seconds(cell["ms"]) for cell in cells or ()]


def _told(lines: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    return table(
        ("time", "lap", "driver", "what", "detail"),
        [
            (
                moment(line["at"], "%H:%M:%S"),
                line.get("lap"),
                line["name"],
                _HAPPENED.get(line["kind"], line["kind"]),
                _detail(line),
            )
            for line in lines
        ],
    )


def _detail(line: Mapping[str, Any]) -> Any:
    if line["kind"] == "fastest":
        return seconds(line.get("value"))
    if "closing_kmh" in line:
        with_whom = f"{line['with']}, " if line.get("with") else ""
        return f"{with_whom}{line.get('impact') or ''} {rounded(line['closing_kmh'], 0)} km/h"
    if line.get("zones"):
        return ", ".join(line["zones"])
    return line.get("previous") or line.get("value")


def _find(session: Mapping[str, Any], given: Any) -> tuple[str, dict[str, Any] | None]:
    """The driver meant by *given*, a name, a part of one or a position. None: the one on screen."""
    picture = session["picture"]
    rows, me = picture["rows"], picture["me"]
    if not given:
        if me is None:
            raise ToolError("There is no car on screen. Say which driver, by name or position.")
        return rows[me["row"]]["name"], rows[me["row"]]
    wanted = str(given).strip().casefold()
    here = [(row["name"], row) for row in rows]
    present = {name for name, _row in here}
    gone = sorted({car["driver"] for car in session["cars"].values()} - present)
    everybody = [*here, *((name, None) for name in gone)]
    for found in (
        [one for one in everybody if one[0].casefold() == wanted],
        [one for one in here if wanted.lstrip("p#") == str(one[1]["pos"])],
        [one for one in everybody if wanted in one[0].casefold()],
    ):
        if len(found) == 1:
            return found[0]
        if found:
            raise ToolError(f"Several drivers are called that: {_names(found)}. Say the position.")
    raise ToolError(f"There is no such driver. They are {_names(everybody)}.")


def _names(drivers: Sequence[tuple[str, dict[str, Any] | None]]) -> str:
    return ", ".join(
        f"{name!r} (position {row['pos']})" if row else repr(name) for name, row in drivers[:60]
    )


def _beside(best: Mapping[str, Any], own: Mapping[str, Any] | None) -> dict[str, Any]:
    """The best lap of a driver corner by corner, beside the best one that Studio recorded."""
    if own is not None and own["time_ms"] == best["time_ms"]:
        own = None  # It is that one.
    theirs = [dict(zip(CORNER, corner, strict=True)) for corner in best["corners"]]
    yours = {
        corner[0]: dict(zip(CORNER, corner, strict=True))
        for corner in (own or {}).get("corners", ())
    }
    heads = {
        "time_ms": "time_s",
        "entry_kmh": "speed_in_kmh",
        "min_kmh": "lowest_kmh",
        "exit_kmh": "speed_out_kmh",
        "slows_m": "slows_m_before_apex",
    }

    def cells(corner: Mapping[str, Any]) -> list[Any]:
        return [seconds(corner.get(key)) if key == "time_ms" else corner.get(key) for key in heads]

    return {
        "best_lap_corner_by_corner": {
            "lap": best["lap"],
            "time_s": seconds(best["time_ms"]),
            "your_best_recorded_lap_s": own and seconds(own["time_ms"]),
            "corners": table(
                ("corner", *heads.values(), *(f"your_{head}" for head in heads.values() if own)),
                [
                    [
                        corner["n"],
                        *cells(corner),
                        *(cells(yours.get(corner["n"], {})) if own else ()),
                    ]
                    for corner in theirs
                ],
            ),
        }
    }


def _own_car(me: Mapping[str, Any], row: Mapping[str, Any]) -> dict[str, Any]:
    def other(car: Mapping[str, Any] | None) -> dict[str, Any] | None:
        if car is None:
            return None
        return {
            "driver": car["name"],
            "position": car["pos"],
            "gap_s": _gap(car, "gap"),
            "gap_change_over_the_last_lap_s": rounded(car.get("trend_s"), 2),
        }

    return {
        "driver": row["name"],
        "position": row["pos"],
        "started": row["grid_pos"],
        "lap": row["lap"],
        "in_the_pits": row["pit"],
        "stops": row["stops"],
        "penalty": row["penalty"] or None,
        "shown_the_blue_flag": row["blue"],
        "this_lap_so_far_s": seconds(me["lap_ms"]),
        "against_its_best_lap_s": seconds(me["delta_ms"]),
        "last_lap_s": seconds(row["last_ms"]),
        "best_lap_s": seconds(row["best_ms"]),
        "mean_of_three_s": seconds(me["pace_3_ms"]),
        "ahead": other(me["ahead"]),
        "behind": other(me["behind"]),
        "fuel_pct": rounded(me["fuel_pct"], 1),
        "fuel_pct_per_lap": rounded(me["fuel_burn_pct_per_lap"]),
        "laps_of_fuel_left": rounded(me["fuel_laps"], 1),
        "laps_of_fuel_over_at_the_finish": rounded(me["fuel_margin_laps"], 1),
        "speed_kmh": rounded(me["speed_kmh"], 0),
        "gear": me["gear"],
        "warning_lamps": me["warnings"],
        "last_stop": me["last_stop"],
        "tyres": table(
            ("wheel", "air_c", "mean_air_c_of_recent_laps", "grip_in_hand_pct"),
            [
                (
                    tyre["corner"],
                    rounded(tyre["temp_c"], 0),
                    rounded(tyre["mean_c"], 0),
                    tyre["grip_pct"],
                )
                for tyre in me["tyres"]
            ],
        ),
        "tyres_lap_by_lap": _tyre_laps(me["tyre_trend"]),
    }


def _tyre_laps(trend: Any) -> dict[str, Any]:
    """The grip in hand of each tyre over the last whole laps, and the air inside it."""
    laps = trend.get("laps") if isinstance(trend, Mapping) else None
    return table(
        (
            "lap",
            *(f"{wheel}_grip_in_hand_pct" for wheel in WHEEL_ORDER_CANON),
            *(f"{wheel}_air_c_in_the_last_sector" for wheel in WHEEL_ORDER_CANON),
        ),
        [
            (
                lap["lap"],
                *(rounded(lap["grip_pct"].get(wheel), 0) for wheel in WHEEL_ORDER_CANON),
                *(rounded(lap["sectors_c"][-1].get(wheel), 0) for wheel in WHEEL_ORDER_CANON),
            )
            for lap in laps or ()
            if lap.get("lap") and lap.get("grip_pct") and lap.get("sectors_c")
        ],
    )


__all__ = ["RaceDesk"]
